"""Type check and lower Retak expressions. Expressions never execute in Python."""

import ast
import math

from .emitter import Emitter
from .model import ALIASES, INTEGERS, NUMBERS, Value, c_string, fail, integer, literal
from .program import Program


class Expressions(Emitter):
    def __init__(self, program: Program):
        super().__init__(program)
        self.locals: dict[str, Value] = {}

    def hint(self, node: ast.expr) -> str | None:
        """Find a concrete operand type to contextualize adjacent integer literals."""
        if isinstance(node, ast.Name) and node.id in self.locals:
            return self.locals[node.id].type
        if isinstance(node, ast.Constant) and isinstance(node.value, float):
            return "f64"
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            name = node.func.id
            if name in self.program.functions:
                return self.program.functions[name].result
            if name in ("len", "argc"):
                return "i64"
            return ALIASES.get(name, name)
        if isinstance(node, ast.Attribute):
            return self.program.records.get(self.hint(node.value), {}).get(node.attr)
        if isinstance(node, ast.Subscript):
            array = self.hint(node.value)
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
                    return Value("str", c_string(node.value))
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
            if base.type not in self.program.arrays:
                fail(node, "indeks için dizi bekleniyor")
            t, n = self.program.arrays[base.type]
            index = self.expr(node.slice)
            if index.type not in INTEGERS:
                fail(node.slice, "indeks tam sayı olmalı")
            self.guard(node, f"(uint64_t){index.code} >= {n}", f"dizi sınırı aşıldı (uzunluk {n})")
            return Value(t, f"{base.code}.items[{index.code}]")
        if isinstance(node, ast.List):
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
                self.emit(f"{result.code} = {yes.code};")
            self.lines.insert(
                start, "    " * self.indent + f"{self.types[yes.type]} {result.code};"
            )
            with self.block("else"):
                self.emit(f"{result.code} = {self.expr(node.orelse, yes.type).code};")
            return result
        fail(node, f"desteklenmeyen ifade ({type(node).__name__})")

    def repeat(self, node: ast.BinOp, expected: str | None) -> Value:
        n = integer(node.right)
        if n is None or n <= 0 or len(node.left.elts) != 1:
            fail(node, "dizi tekrarı için [değer] * pozitif_sabit bekleniyor")
        element = self.program.arrays[expected][0] if expected in self.program.arrays else None
        item = self.expr(node.left.elts[0], element)
        result = self.temp(self.program.array(node, item.type, n))
        with self.block(f"for (int k = 0; k < {n}; ++k)"):
            self.emit(f"{result.code}.items[k] = {item.code};")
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
            value = self.temp("u64" if uns else "i64", f"{parser}({value.code}, {node.lineno})")
        if value.type not in INTEGERS:
            fail(node, "yalnızca metin veya tam sayı dönüştürülebilir")
        if value.type == t:
            return value
        return self.checked(node, t, "add", value.code, "0")

    def call(self, node: ast.Call) -> Value:
        if not isinstance(node.func, ast.Name) or node.keywords:
            fail(node, "yalnızca adla ve konumsal argümanlarla çağrı yapılabilir")
        name = node.func.id
        if name == "print":
            return self.print_values(node)
        fn = self.program.functions.get(name)
        fields = self.program.records.get(name)
        t = ALIASES.get(name, name)
        if fn:
            count = len(fn.params)
        elif fields:
            count = len(fields)
        elif t in NUMBERS or name in ("len", "arg", "argc"):
            count = 0 if name == "argc" else 1
        else:
            fail(node, f"bilinmeyen fonksiyon '{name}'")
        if len(node.args) != count:
            fail(node, f"'{name}' için {count} argüman bekleniyor")
        if t in NUMBERS:
            return self.cast(node, t)
        if name == "argc":
            return Value("i64", "rk_argc")
        if name == "arg":
            index = self.expr(node.args[0])
            if index.type not in INTEGERS:
                fail(node, "arg indeksi tam sayı olmalı")
            return self.temp("str", f"rk_arg((uint64_t){index.code}, {node.lineno})")
        if name == "len":
            value = self.expr(node.args[0])
            if value.type == "str":
                return self.temp("i64", f"rk_len({value.code})")
            if value.type in self.program.arrays:
                return literal(node, self.program.arrays[value.type][1], "i64")
            fail(node, "len için dizi veya str bekleniyor")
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
        return self.temp(fn.result, call)

    def print_values(self, node: ast.Call) -> Value:
        formats, args = [], []
        for arg in node.args:
            value = self.expr(arg)
            t, code = value.type, value.code
            if t == "str":
                formats.append("%s")
                args.append(code)
            elif t == "bool":
                formats.append("%s")
                args.append(f'({code} ? "True" : "False")')
            elif t == "f64":
                formats.append("%.17g")
                args.append(code)
            elif t in INTEGERS:
                signed = t.startswith("i")
                formats.append("%lld" if signed else "%llu")
                args.append(f"({'long long' if signed else 'unsigned long long'}){code}")
            else:
                fail(arg, "print için metin, bool veya sayı bekleniyor")
        fmt = c_string(" ".join(formats) + "\n")
        self.emit("printf(" + ", ".join([fmt] + args) + ");")
        return Value("void", "")
