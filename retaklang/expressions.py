"""Type check and lower Retak expressions. Expressions never execute in Python."""

import ast
import math

from .emitter import Emitter
from .model import ALIASES, FILE_OPS, INTEGERS, NUMBERS, Value, c_string, fail, integer, literal
from .program import Program
from .stdlib import FUNCTIONS, PREFIXES


class Expressions(Emitter):
    def __init__(self, program: Program):
        super().__init__(program)
        self.modules = set()
        self.print_node = None
        self.locals: dict[str, Value] = {}

    def hint(self, node: ast.expr) -> str | None:
        """Find a concrete operand type to contextualize adjacent integer literals."""
        if isinstance(node, ast.Name) and node.id in self.locals:
            return self.locals[node.id].type
        if isinstance(node, ast.Constant) and isinstance(node.value, float):
            return "f64"
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
            t = self.hint(node.func.value)
            if t in self.program.lists:
                if node.func.attr == "pop":
                    return self.program.lists[t]
                if node.func.attr == "copy":
                    return t
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            name = node.func.id
            if name in FUNCTIONS:
                return FUNCTIONS[name][2][0]
            if name in self.program.functions:
                return self.program.functions[name].result
            if name in ("len", "argc"):
                return "i64"
            return ALIASES.get(name, name)
        if isinstance(node, ast.Attribute):
            return self.program.records.get(self.hint(node.value), {}).get(node.attr)
        if isinstance(node, ast.Subscript):
            array = self.hint(node.value)
            if array in self.program.lists:
                return self.program.lists[array]
            if array in self.program.arrays:
                return self.program.arrays[array][0]
        if isinstance(node, ast.UnaryOp):
            return self.hint(node.operand)
        if isinstance(node, ast.BinOp):
            if isinstance(node.op, (ast.LShift, ast.RShift)):
                return self.hint(node.left)
            return self.hint(node.left) or self.hint(node.right)
        return None

    def expr(self, node: ast.expr, expected: str | None = None) -> Value:
        value = self.lower(node, expected)
        if value.type == "void":
            fail(node, "bu çağrı değer döndürmüyor")
        if expected is not None and value.type != expected:
            fail(node, f"tip uyuşmazlığı: {expected} bekleniyor, {value.type} bulundu")
        return value

    def lower(self, node: ast.expr, expected: str | None) -> Value:
        number = integer(node)
        if number is not None:
            return literal(node, number, expected if expected in NUMBERS else "i64")
        if isinstance(node, ast.Constant):
            if isinstance(node.value, float):
                if not math.isfinite(node.value):
                    fail(node, "sonlu olmayan f64 sabiti")
                return Value("f64", f"({node.value.hex()})")
            if type(node.value) is bool:
                return Value("bool", "true" if node.value else "false")
            if isinstance(node.value, str):
                if "\0" in node.value:
                    fail(node, "metinde NUL karakteri kullanılamaz")
                try:
                    return Value("str", "((rk_str){" + c_string(node.value) + ", NULL})")
                except UnicodeEncodeError:
                    fail(node, "geçersiz UTF-8 metni")
            fail(node, "yalnızca sayı, bool ve str sabitleri desteklenir")
        if isinstance(node, ast.Name):
            if node.id not in self.locals:
                fail(node, f"tanımsız değişken '{node.id}'")
            return self.locals[node.id]
        if isinstance(node, ast.Call):
            return self.call(node)
        if isinstance(node, ast.Attribute):
            base = self.expr(node.value)
            fields = self.program.records.get(base.type, {})
            if node.attr not in fields:
                fail(node, f"{base.type} tipinde '{node.attr}' alanı yok")
            index = list(fields).index(node.attr)
            return Value(fields[node.attr], f"{base.code}.f{index}")
        if isinstance(node, ast.Subscript):
            base = self.expr(node.value)
            if base.type not in self.program.arrays and base.type not in self.program.lists:
                fail(node, "indeks için dizi veya liste bekleniyor")
            index = self.expr(node.slice)
            if index.type not in INTEGERS:
                fail(node.slice, "indeks tam sayı olmalı")
            if base.type in self.program.lists:
                self.bounds(node, base, index)
                # A later operand may reallocate or pop the list.
                return self.temp(self.program.lists[base.type], f"{base.code}->items[{index.code}]")
            t, n = self.program.arrays[base.type]
            self.guard(node, f"(uint64_t){index.code} >= {n}", f"dizi sınırı aşıldı (uzunluk {n})")
            return Value(t, f"{base.code}.items[{index.code}]")
        if isinstance(node, ast.List):
            if expected in self.program.lists:
                element = self.program.lists[expected]
                symbol = self.types[expected]
                result = self.temp(expected, f"{symbol}_new(RK_AT({node.lineno}))", owned=True)
                if node.elts:
                    self.emit(
                        f"{symbol}_reserve({result.code}, {len(node.elts)}, RK_AT({node.lineno}));"
                    )
                for item in node.elts:
                    value = self.expr(item, element)
                    self.emit(
                        f"{symbol}_append({result.code}, {value.code}, RK_AT({item.lineno}));"
                    )
                return result
            if not node.elts:
                fail(node, "boş dizi desteklenmiyor")
            element = self.program.arrays[expected][0] if expected in self.program.arrays else None
            items = []
            for item in node.elts:
                value = self.expr(item, element)
                element = value.type
                items.append(value.code)
            t = self.program.array(node, element, len(items))
            return self.temp(t, "{ .items = { " + ", ".join(items) + " } }")
        if isinstance(node, ast.BinOp):
            if isinstance(node.op, ast.Mult) and isinstance(node.left, ast.List):
                return self.repeat(node, expected)
            hint = expected if expected in NUMBERS else self.hint(node)
            left = self.expr(node.left, hint if hint in NUMBERS else None)
            right_t = None if isinstance(node.op, (ast.LShift, ast.RShift)) else left.type
            right = self.expr(node.right, right_t)
            return self.binary(node, node.op, left, right)
        if isinstance(node, ast.UnaryOp):
            if isinstance(node.op, ast.Not):
                return self.temp("bool", "!" + self.expr(node.operand, "bool").code)
            value = self.expr(node.operand, expected)
            if value.type == "f64" and isinstance(node.op, (ast.UAdd, ast.USub)):
                return (
                    value if isinstance(node.op, ast.UAdd) else self.temp("f64", f"-{value.code}")
                )
            if value.type not in INTEGERS:
                fail(node, "tam sayı bekleniyor")
            if isinstance(node.op, ast.USub):
                return self.checked(node, value.type, "sub", "0", value.code)
            if isinstance(node.op, ast.Invert):
                return self.temp(value.type, f"({self.types[value.type]})~{value.code}")
            if isinstance(node.op, ast.UAdd):
                return value
        if isinstance(node, ast.Compare):
            if len(node.ops) != 1:
                fail(node, "zincirleme karşılaştırma için 'and' kullanın")
            other = node.comparators[0]
            hint = self.hint(node.left) or self.hint(other)
            left = self.expr(node.left, hint if hint in NUMBERS else None)
            return self.compare(node, left, self.expr(other, left.type))
        if isinstance(node, ast.BoolOp):
            result = self.temp("bool", self.expr(node.values[0], "bool").code)
            test = result.code if isinstance(node.op, ast.And) else f"!{result.code}"
            for operand in node.values[1:]:
                with self.block(f"if ({test})"):
                    self.emit(f"{result.code} = {self.expr(operand, 'bool').code};")
            return result
        if isinstance(node, ast.IfExp):
            test = self.expr(node.test, "bool")
            # Infer the result in the first arm, but declare it before the branch.
            start = len(self.lines)
            with self.block(f"if ({test.code})"):
                yes = self.expr(node.body, expected)
                result = self.fresh(yes.type)
                self.emit(f"{result.code} = {self.keep(yes)};")
            self.lines.insert(start, "    " * self.indent + self.declaration(result))
            with self.block("else"):
                self.emit(f"{result.code} = {self.keep(self.expr(node.orelse, yes.type))};")
            return result
        fail(node, f"desteklenmeyen ifade ({type(node).__name__})")

    def repeat(self, node: ast.BinOp, expected: str | None) -> Value:
        if expected in self.program.lists and len(node.left.elts) == 1:
            t = self.program.lists[expected]
            item = self.expr(node.left.elts[0], t)
            n = self.expr(node.right)
            if n.type not in INTEGERS:
                fail(node.right, "liste uzunluğu tam sayı olmalı")
            count = self.temp("u64", f"(uint64_t){n.code}").code
            symbol = self.types[expected]
            result = self.temp(expected, f"{symbol}_new(RK_AT({node.lineno}))", owned=True)
            self.emit(f"{symbol}_reserve({result.code}, {count}, RK_AT({node.lineno}));")
            with self.block(f"for (uint64_t k = 0; k < {count}; ++k)"):
                self.emit(f"{symbol}_append({result.code}, {item.code}, RK_AT({node.lineno}));")
            return result
        n = integer(node.right)
        if n is None or n <= 0 or len(node.left.elts) != 1:
            fail(node, "dizi tekrarı için [değer] * pozitif_sabit bekleniyor")
        element = self.program.arrays[expected][0] if expected in self.program.arrays else None
        item = self.expr(node.left.elts[0], element)
        result = self.temp(self.program.array(node, item.type, n))
        with self.block(f"for (int k = 0; k < {n}; ++k)"):
            self.emit(f"{result.code}.items[k] = {self.keep(item)};")
        return result

    def cast(self, node: ast.Call, t: str) -> Value:
        arg = node.args[0]
        if integer(arg) is not None:
            return self.expr(arg, t)
        value = self.expr(arg)
        if t == "f64":
            if value.type == t:
                return value
            if value.type not in INTEGERS:
                fail(node, "f64 dönüşümü için sayı gerekli")
            if value.type in ("u64", "i64"):
                test = f"{value.code} > 9007199254740992LL"
                if value.type == "i64":
                    test += f" || {value.code} < -9007199254740992LL"
                self.guard(node, test, "f64 için güvenli tam sayı aralığı aşıldı")
            return self.temp(t, f"(double){value.code}")
        if value.type == "str":
            uns = t.startswith("u")
            parser = "rk_unsigned" if uns else "rk_signed"
            value = self.temp(
                "u64" if uns else "i64", f"{parser}({value.code}.data, RK_AT({node.lineno}))"
            )
        if value.type not in INTEGERS:
            fail(node, "yalnızca metin veya tam sayı dönüştürülebilir")
        if value.type == t:
            return value
        return self.checked(node, t, "add", value.code, "0")

    def bounds(self, node, base, index):
        self.guard(node, f"(uint64_t){index.code} >= {base.code}->len", "liste sınırı aşıldı")

    def method(self, node: ast.Call) -> Value:
        base = self.expr(node.func.value)
        name = node.func.attr
        if base.type not in self.program.lists or name not in (
            "append",
            "pop",
            "clear",
            "copy",
            "reserve",
        ):
            fail(node, f"'{base.type}' için bilinmeyen metot '{name}'")
        if len(node.args) != int(name in ("append", "reserve")):
            fail(node, f"'{name}' için yanlış argüman sayısı")
        t = self.program.lists[base.type]
        symbol = self.types[base.type]
        args = [base.code]
        if name == "append":
            args.append(self.expr(node.args[0], t).code)
        elif name == "reserve":
            size = self.expr(node.args[0])
            if size.type not in INTEGERS:
                fail(node, "liste kapasitesi tam sayı olmalı")
            args.append(f"(uint64_t){size.code}")
        if name != "clear":
            args.append(f"RK_AT({node.lineno})")
        call = f"{symbol}_{name}({', '.join(args)})"
        if name in ("pop", "copy"):
            return self.temp(t if name == "pop" else base.type, call, owned=True)
        self.emit(call + ";")
        return Value("void", "")

    def file_operation(self, node, name):
        if len(node.args) != FILE_OPS[name]:
            fail(node, f"'{name}' için {FILE_OPS[name]} argüman bekleniyor")
        args = [self.expr(arg, "str").code for arg in node.args]
        site = f"RK_AT({node.lineno})"
        if name in ("read_text", "file_exists"):
            t = "str" if name == "read_text" else "bool"
            return self.temp(t, f"rk_{name}({args[0]}, {site})", owned=True)
        append = "true" if name == "append_text" else "false"
        self.emit(f"rk_write_text({args[0]}, {args[1]}, {append}, {site});")
        return Value("void", "")

    def call(self, node: ast.Call) -> Value:
        if not node.keywords and isinstance(node.func, ast.Attribute):
            return self.method(node)
        if not node.keywords and isinstance(node.func, ast.Subscript):
            t = self.program.annotation(node.func)
            if t not in self.program.lists or node.args:
                fail(node, "list[T]() bekleniyor")
            return self.temp(t, f"{self.types[t]}_new(RK_AT({node.lineno}))", owned=True)
        if not isinstance(node.func, ast.Name) or node.keywords:
            fail(node, "yalnızca adla ve konumsal argümanlarla çağrı yapılabilir")
        name = node.func.id
        if name in FUNCTIONS:
            module, operation, (result, *params) = FUNCTIONS[name]
            self.modules.add(module)
            if len(node.args) != len(params):
                fail(node, f"{module}.{operation} için {len(params)} argüman bekleniyor")
            if module == "sqlite" or (module == "web" and operation == "html"):
                first = node.args[0]
                if not isinstance(first, ast.Constant) or not isinstance(first.value, str):
                    fail(first, f"{module}.{operation} için ilk argüman metin sabiti olmalı")
            if module == "web" and operation == "show":
                val = self.expr(node.args[0])
                if val.type == "str":
                    self.emit(f"rk_web_text({val.code}, RK_AT({node.lineno}));")
                elif val.type in NUMBERS or val.type == "bool":
                    fmt, arg = self.scalar_format(node, val, "web.show")
                    with self.block(""):
                        self.emit(f"if (!rk_started) rk_web_status(200, RK_AT({node.lineno}));")
                        self.emit("char digits[64];")
                        self.emit(f'snprintf(digits, sizeof digits, "{fmt}", {arg});')
                        self.emit(f"rk_web_write(digits, strlen(digits), RK_AT({node.lineno}));")
                else:
                    fail(node, "web.show için metin, sayı veya bool bekleniyor")
                return Value("void", "")
            if module == "sqlite":
                self.program.list_type("str")
            args = [self.expr(arg, t).code for arg, t in zip(node.args, params, strict=True)]
            args.append(f"RK_AT({node.lineno})")
            call = f"{PREFIXES[module]}_{operation}({', '.join(args)})"
            if result == "void":
                self.emit(call + ";")
                return Value("void", "")
            return self.temp(result, call, owned=True)
        if name in FILE_OPS:
            if self.program.game:
                fail(node, "oyun hedefinde dosya işlemleri henüz desteklenmiyor")
            return self.file_operation(node, name)
        if name == "print":
            self.print_node = node
            return self.print_values(node)
        fn = self.program.functions.get(name)
        fields = self.program.records.get(name)
        t = ALIASES.get(name, name)
        if fn:
            count = len(fn.params)
        elif fields:
            count = len(fields)
        elif t in NUMBERS or name in ("str", "len", "arg", "argc"):
            count = 0 if name == "argc" else 1
        else:
            fail(node, f"bilinmeyen fonksiyon '{name}'")
        if len(node.args) != count:
            fail(node, f"'{name}' için {count} argüman bekleniyor")
        if t in NUMBERS:
            return self.cast(node, t)
        if name == "str":
            value = self.expr(node.args[0])
            if value.type == "str":
                return value
            fmt, arg = self.scalar_format(node, value, "str")
            if value.type == "bool":
                return Value("str", f"((rk_str){{{arg}, NULL}})")
            result = self.temp("str")
            with self.block(""):
                self.emit("char digits[64];")
                self.emit(f'int n = snprintf(digits, sizeof digits, "{fmt}", {arg});')
                self.guard(node, "n < 0 || (size_t)n >= sizeof digits", "sayı metne çevrilemedi")
                self.emit(
                    f'{result.code} = rk_join_bytes(digits, (size_t)n, "", 0, RK_AT({node.lineno}));'
                )
            return result
        if name == "argc":
            return Value("i64", "rk_argc")
        if name == "arg":
            index = self.expr(node.args[0])
            if index.type not in INTEGERS:
                fail(node, "arg indeksi tam sayı olmalı")
            return self.temp("str", f"rk_arg((uint64_t){index.code}, RK_AT({node.lineno}))")
        if name == "len":
            value = self.expr(node.args[0])
            if value.type == "str":
                if isinstance(node.args[0], ast.Constant):
                    return literal(node, len(node.args[0].value), "i64")
                return self.temp("i64", f"rk_len({value.code}.data)")
            if value.type in self.program.lists:
                return self.temp("i64", f"(int64_t){value.code}->len")
            if value.type in self.program.arrays:
                return literal(node, self.program.arrays[value.type][1], "i64")
            fail(node, "len için liste, dizi veya str bekleniyor")
        params = fn.params if fn else list(fields.items())
        args = ", ".join(
            self.expr(arg, t).code for arg, (_, t) in zip(node.args, params, strict=True)
        )
        if fields:
            return self.temp(name, "{ " + args + " }")
        call = f"{fn.symbol}(rk_budget{', ' + args if args else ''})"
        if fn.result == "void":
            self.emit(f"{call};")
            return Value("void", "")
        return self.temp(fn.result, call, owned=True)

    @staticmethod
    def scalar_format(node, value, operation):
        t, code = value.type, value.code
        if t == "str":
            return "%s", code + ".data"
        if t == "bool":
            return "%s", f'({code} ? "True" : "False")'
        if t == "f64":
            return "%.17g", code
        if t in INTEGERS:
            if t.startswith("u"):
                return "%llu", f"(unsigned long long){code}"
            return "%lld", f"(long long){code}"
        fail(node, f"{operation} için metin, bool veya sayı bekleniyor")

    def print_values(self, node: ast.Call) -> Value:
        formats, args = [], []
        for arg in node.args:
            fmt, value = self.scalar_format(arg, self.expr(arg), "print")
            formats.append(fmt)
            args.append(value)
        fmt = c_string(" ".join(formats) + "\n")
        self.emit("printf(" + ", ".join([fmt] + args) + ");")
        return Value("void", "")
