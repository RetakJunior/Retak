"""Retak statement checking and compilation to a self-contained C source file."""

import ast
from contextlib import contextmanager
from importlib.resources import files

from . import game
from .desktop import MARKER
from .expressions import Expressions
from .model import INTEGERS, CompileError, Value, c_string, fail
from .parser import CountedFor
from .program import Program
from .reductions import bulk_append, reduction_bound
from .stdlib import SQLITE, WEB

# The budget counts source values and compiler temporaries, not actual machine
# stack offsets. Passing it by value also covers calls through mutual recursion.
CALL_BUDGET = 1024 * 1024


class Compiler(Expressions):
    def __init__(self, program: Program, optimize=True):
        super().__init__(program)
        self.optimize = optimize
        self.loops = 0
        self.result: str | None = None

    @contextmanager
    def scope(self, head: str, loop: bool = False):
        outer = self.locals
        self.locals = outer.copy()
        self.loops += loop
        with self.block(head):
            yield
        self.loops -= loop
        self.locals = outer

    def body(self, statements: list[ast.stmt]) -> bool:
        """True when control cannot fall through this block."""
        ends = False
        for stmt in statements:
            if ends:
                fail(stmt, "ulaşılamayan komut")
            ends = self.statement(stmt)
        return ends

    def location(self, node: ast.expr, checks: list) -> Value:
        if isinstance(node, ast.Name):
            return self.expr(node)
        if isinstance(node, ast.Attribute):
            base = self.location(node.value, checks)
            fields = self.program.records.get(base.type, {})
            if node.attr not in fields:
                fail(node, f"{base.type} tipinde '{node.attr}' alanı yok")
            return Value(fields[node.attr], f"{base.code}.f{list(fields).index(node.attr)}")
        if isinstance(node, ast.Subscript):
            base = self.location(node.value, checks)
            dynamic = base.type in self.program.lists
            if dynamic:
                # Pin the list, never an address inside its reallocatable buffer.
                base = self.temp(base.type, base.code)
                checks.clear()
            index = self.expr(node.slice)
            if index.type not in INTEGERS:
                fail(node.slice, "indeks tam sayı olmalı")
            for check in checks:
                self.bounds(*check)
            if dynamic:
                self.bounds(node, base, index)
                checks.append((node, base, index))
                return Value(self.program.lists[base.type], f"{base.code}->items[{index.code}]")
            if base.type not in self.program.arrays:
                fail(node, "indeks için dizi veya liste bekleniyor")
            t, n = self.program.arrays[base.type]
            self.guard(node, f"(uint64_t){index.code} >= {n}", f"dizi sınırı aşıldı (uzunluk {n})")
            return Value(t, f"{base.code}.items[{index.code}]")
        fail(node, "atamanın solunda değişken, alan veya dizi elemanı bekleniyor")

    def statement(self, node: ast.stmt) -> bool:
        if isinstance(node, ast.AnnAssign):
            if not isinstance(node.target, ast.Name) or not node.simple or node.value is None:
                fail(node, "değişkeni 'ad: tip = değer' biçiminde başlatın")
            name = node.target.id
            self.program.available(name, node)
            if name in self.locals:
                fail(node, f"'{name}' değişkeni zaten tanımlı")
            t = self.program.annotation(node.annotation)
            self.locals[name] = self.temp(t, self.expr(node.value, t).code)
        elif isinstance(node, ast.Assign):
            if len(node.targets) != 1:
                fail(node, "tek bir atama hedefi bekleniyor")
            target = node.targets[0]
            if isinstance(target, ast.Name) and target.id not in self.locals:
                self.program.available(target.id, target)
                value = self.expr(node.value)
                self.locals[target.id] = self.temp(value.type, value.code)
            else:
                checks = []
                location = self.location(target, checks)
                value = self.expr(node.value, location.type)
                for check in checks:
                    self.bounds(*check)
                self.assign(location, value)
        elif isinstance(node, ast.AugAssign):
            checks = []
            location = self.location(node.target, checks)
            old = self.temp(location.type, location.code) if checks else location
            t = None if isinstance(node.op, (ast.LShift, ast.RShift)) else location.type
            value = self.binary(node, node.op, old, self.expr(node.value, t))
            for check in checks:
                self.bounds(*check)
            self.assign(location, value)
        elif isinstance(node, ast.Expr) and isinstance(node.value, ast.Call):
            self.call(node.value)
        elif isinstance(node, ast.Return):
            if self.result is None:
                fail(node, "return yalnızca fonksiyon içinde kullanılabilir")
            if self.result == "void":
                if node.value is not None and not (
                    isinstance(node.value, ast.Constant) and node.value.value is None
                ):
                    fail(node, "bir değer döndürmek için fonksiyonun dönüş tipini belirtin")
                self.emit("return;")
            else:
                if node.value is None:
                    fail(node, f"{self.result} dönüş değeri bekleniyor")
                self.emit(f"return {self.keep(self.expr(node.value, self.result))};")
            return True
        elif isinstance(node, ast.If):
            test = self.expr(node.test, "bool")
            with self.scope(f"if ({test.code})"):
                then_ends = self.body(node.body)
            if node.orelse:
                with self.scope("else"):
                    else_ends = self.body(node.orelse)
                return then_ends and else_ends
        elif isinstance(node, ast.While):
            if node.orelse:
                fail(node, "while-else desteklenmiyor")
            with self.scope("while (true)", loop=True):
                test = self.expr(node.test, "bool")
                self.emit(f"if (!{test.code}) break;")
                self.body(node.body)
        elif isinstance(node, CountedFor):
            with self.scope(""):
                self.statement(node.initial)
                if self.locals[node.step.target.id].type not in INTEGERS:
                    fail(node.initial, "for sayacı tam sayı olmalı")
                # Stepping at re-entry makes continue run the step exactly once.
                # C block exits also release managed temporaries on every path.
                first = self.temp("bool", "true").code
                with self.scope("while (true)", loop=True):
                    with self.scope(f"if (!{first})"):
                        self.statement(node.step)
                    self.emit(f"{first} = false;")
                    test = self.expr(node.test, "bool")
                    self.emit(f"if (!{test.code}) break;")
                    self.body(node.body)
        elif isinstance(node, ast.For):
            self.for_loop(node)
        elif isinstance(node, (ast.Continue, ast.Break)):
            if not self.loops:
                fail(node, "döngü dışında break veya continue kullanılamaz")
            self.emit("break;" if isinstance(node, ast.Break) else "continue;")
            return True
        elif isinstance(node, ast.Assert):
            reason = "doğrulama başarısız"
            if node.msg is not None:
                if not isinstance(node.msg, ast.Constant) or not isinstance(node.msg.value, str):
                    fail(node.msg, "assert mesajı metin sabiti olmalı")
                self.expr(node.msg, "str")
                reason = node.msg.value
            test = self.expr(node.test, "bool")
            self.guard(node, f"!{test.code}", reason)
        elif not isinstance(node, ast.Pass):
            fail(node, f"desteklenmeyen komut ({type(node).__name__})")
        return False

    def for_loop(self, node: ast.For):
        if node.orelse or not isinstance(node.target, ast.Name):
            fail(node, "for için tek değişken bekleniyor, for-else desteklenmiyor")
        name = node.target.id
        self.program.available(name, node.target)
        seq = node.iter
        if isinstance(seq, ast.Call) and isinstance(seq.func, ast.Name) and seq.func.id == "range":
            if seq.keywords or not 1 <= len(seq.args) <= 3:
                fail(seq, "range bir, iki veya üç konumsal argüman alır")
            t = next((self.hint(a) for a in seq.args if self.hint(a) in INTEGERS), "i64")
            # Capture start, end and step exactly once, even when the body
            # reassigns their source variables. Overflow steps end the range.
            values = [self.temp(t, self.expr(arg, t).code).code for arg in seq.args]
            i = self.temp(t, "0" if len(values) == 1 else values[0]).code
            end = values[0] if len(values) == 1 else values[1]
            step = values[2] if len(values) == 3 else "1"
            if len(values) == 3:
                self.guard(seq, f"{step} == 0", "range adımı sıfır olamaz")
            test = f"{i} < {end}"
            if t.startswith("i") and len(values) == 3:
                test = f"({step} > 0 ? {test} : {i} > {end})"
            # With a unit step the exclusive upper bound proves ++i fits.
            advance = f"++{i}"
            if len(values) == 3:
                done = self.temp("bool", "false").code
                advance = f"{done} = __builtin_add_overflow({i}, {step}, &{i})"
                test = f"!{done} && {test}"

            def emit_loop():
                with self.scope(f"for (; {test}; {advance})", loop=True):
                    self.locals[name] = self.temp(t, i)
                    self.body(node.body)

            proof = reduction_bound(node, t, self.locals) if self.optimize else None
            bulk = bulk_append(node, self.locals, self.program.lists) if self.optimize else None
            if bulk:
                dest, arg = bulk
                element = self.program.lists[dest.type]
                with self.block(f"if ({end} > 0)"):
                    count = self.temp("u64", f"(uint64_t){end}").code
                    start = self.temp("u64", f"{dest.code}->len").code
                    self.guard(arg, f"{count} > INT64_MAX - {start}", "liste kapasitesi aşıldı")
                    self.emit(
                        f"{self.types[dest.type]}_reserve({dest.code}, {start} + {count}, RK_AT({arg.lineno}));"
                    )
                    with self.scope(f"for (; {test}; {advance})", loop=True):
                        self.locals[name] = self.temp(t, i)
                        value = self.expr(arg, element)
                        self.emit(f"{dest.code}->items[{start} + (uint64_t){i}] = {value.code};")
                    self.emit(f"{dest.code}->len = {start} + {count};")
            elif proof:
                acc, term = proof
                # Division avoids overflow in the guard itself. When the bound
                # is inconclusive, retain the exact per-operation checks.
                room = f"(UINT{t[1:]}_MAX - {acc.code})"
                with self.block(f"if ({end} <= {room} / {max(1, term)}ULL)"):
                    self.proven_type = t
                    emit_loop()
                    self.proven_type = None
                with self.block("else"):
                    emit_loop()
            else:
                emit_loop()
        else:
            value = self.expr(seq)
            if value.type in self.program.lists:
                element = self.program.lists[value.type]
                items = self.temp(value.type, value.code).code
                length = self.temp("i64", f"(int64_t){items}->len").code
                i = self.temp("i64", "0").code
                with self.scope(f"for (; {i} < {length}; ++{i})", loop=True):
                    self.guard(
                        seq, f"{items}->len != (size_t){length}", "döngüde liste uzunluğu değişti"
                    )
                    self.locals[name] = self.temp(element, f"{items}->items[{i}]")
                    self.body(node.body)
                return
            if value.type not in self.program.arrays:
                fail(seq, "for için range, liste veya dizi bekleniyor")
            element, n = self.program.arrays[value.type]
            snapshot = self.temp(value.type, value.code)
            i = self.temp("i64", "0").code
            with self.scope(f"for (; {i} < {n}; ++{i})", loop=True):
                self.locals[name] = self.temp(element, f"{snapshot.code}.items[{i}]")
                self.body(node.body)

    def generate(self, filename: str) -> str:
        p = self.program
        prototypes = [p.signature(fn) + ";" for fn in p.functions.values()]
        for fn in p.functions.values():
            self.emit("#undef RK_SOURCE")
            self.emit(f"#define RK_SOURCE {c_string(fn.node.origin[0])}")
            self.result = fn.result
            self.storage = 1024
            with self.scope(p.signature(fn)):
                cost = f"{fn.symbol}_cost"
                self.guard(fn.node, f"rk_budget < {cost}", "çağrı bütçesi aşıldı")
                self.emit(f"rk_budget -= {cost};")
                for index, (name, t) in enumerate(fn.params):
                    p.available(name, fn.node.args.args[index])
                    self.storage += max(8, p.sizes[t])
                    self.locals[name] = (
                        self.temp(t, f"p{index}") if t in p.managed else Value(t, f"p{index}")
                    )
                ends = self.body(fn.node.body)
                if fn.result != "void" and not ends:
                    fail(fn.node, f"'{fn.node.name}' her yolda değer döndürmeli")
                if self.storage > CALL_BUDGET:
                    fail(fn.node, "fonksiyonun yerel değerleri çağrı bütçesini aşıyor")
                prototypes.append(f"enum {{ {cost} = {self.storage} }};")
        self.emit("#undef RK_SOURCE")
        self.emit(f"#define RK_SOURCE {c_string(filename)}")
        self.result = None
        self.storage = 0
        if p.game:
            if self.modules - {"game"}:
                raise CompileError("oyun hedefi web, sqlite veya desktop ile birleştirilemez")
            return game.generate(p, prototypes, self.lines, CALL_BUDGET)
        with self.scope("int main(int argc, char **argv)"):
            self.emit(f"size_t rk_budget = {CALL_BUDGET} - rk_script_cost;")
            self.emit("rk_argc = argc > 0 ? argc - 1 : 0;")
            self.emit("rk_argv = argc > 0 ? argv + 1 : argv;")
            if "main" in p.functions:
                entry = p.functions["main"]
                if entry.result == "void":
                    self.emit(f"{entry.symbol}(rk_budget);")
                else:
                    code = self.temp(entry.result, f"{entry.symbol}(rk_budget)").code
                    self.guard(entry.node, f"(uint64_t){code} > 255", "çıkış kodu 0..255 olmalı")
                    self.emit(f"return (int){code};")
            else:
                self.body(p.script)
            if "main" not in p.functions or p.functions["main"].result == "void":
                self.emit("return 0;")
        if self.storage > CALL_BUDGET:
            raise CompileError("üst düzey yerel değerler çağrı bütçesini aşıyor")
        prototypes.append(f"enum {{ rk_script_cost = {self.storage} }};")
        runtime = files("retaklang").joinpath("runtime.h").read_text(encoding="utf-8")
        markers = ""
        extra = []
        if "desktop" in self.modules:
            markers += MARKER
            for header in ("desktop_abi.h", "desktop.h"):
                runtime += "\n" + files("retaklang").joinpath(header).read_text(encoding="utf-8")
        if "sqlite" in self.modules:
            markers += SQLITE
            # The SQL adapter uses the same generated ownership helpers as user lists.
            symbol = self.types["list[str]"]
            sql = files("retaklang").joinpath("sqlite.h").read_text(encoding="utf-8")
            extra.append(sql.replace("RK_STRINGS", symbol))
        if "web" in self.modules:
            if self.print_node:
                fail(self.print_node, "web yanıtında print yerine web.text veya web.html kullanın")
            if "desktop" in self.modules:
                raise CompileError("web ve masaüstü aynı programda kullanılamaz")
            markers += WEB
            extra.append(files("retaklang").joinpath("web.h").read_text(encoding="utf-8"))
        return markers + "\n".join(
            [
                f"#define RK_SOURCE {c_string(filename)}",
                runtime,
                *p.typedefs,
                *extra,
                *prototypes,
                *self.lines,
                "",
            ]
        )


def compile_source(source: str, filename: str = "<retak>", *, optimize=True) -> str:
    try:
        return Compiler(Program(source, filename), optimize).generate(filename)
    except RecursionError:
        raise CompileError("ifade veya blok fazla iç içe") from None
