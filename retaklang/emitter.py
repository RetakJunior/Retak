"""C11 lowering. Materialize checked operations and calls in source order."""

import ast
from contextlib import contextmanager

from .model import INTEGERS, NUMBERS, Value, c_string, fail, limits
from .program import Program

CHECKED = {ast.Add: "add", ast.Sub: "sub", ast.Mult: "mul"}
BITWISE = {ast.BitAnd: "&", ast.BitOr: "|", ast.BitXor: "^"}
FLOAT_OPS = {ast.Add: "+", ast.Sub: "-", ast.Mult: "*", ast.Div: "/"}
COMPARE = {ast.Lt: "<", ast.LtE: "<=", ast.Gt: ">", ast.GtE: ">=", ast.Eq: "==", ast.NotEq: "!="}


class Emitter:
    def __init__(self, program: Program):
        self.program = program
        self.types = program.c_types
        self.lines: list[str] = []
        self.indent = 0
        self.serial = 0
        self.storage = 0

    def emit(self, text: str):
        self.lines.append("    " * self.indent + text)

    @contextmanager
    def block(self, head: str):
        self.emit(head + " {")
        self.indent += 1
        yield
        self.indent -= 1
        self.emit("}")

    def fresh(self, t: str) -> Value:
        self.storage += max(8, self.program.sizes[t])
        self.serial += 1
        return Value(t, f"v{self.serial}")

    def temp(self, t: str, expression: str | None = None) -> Value:
        value = self.fresh(t)
        initializer = "" if expression is None else f" = {expression}"
        self.emit(f"{self.types[t]} {value.code}{initializer};")
        return value

    def guard(self, node: ast.AST, condition: str, reason: str):
        self.emit(f"if ({condition}) rk_fail({node.lineno}, {c_string(reason)});")

    def checked(self, node: ast.AST, t: str, op: str, x: str, y: str) -> Value:
        out = self.temp(t)
        self.guard(node, f"__builtin_{op}_overflow({x}, {y}, &{out.code})", f"{t} taşması")
        return out

    def binary(self, node: ast.AST, op: ast.operator, left: Value, right: Value) -> Value:
        t, x, y = left.type, left.code, right.code
        if t == right.type == "f64":
            if type(op) not in FLOAT_OPS:
                fail(node, "f64 yalnızca +, -, * ve / işlemlerini destekler")
            if isinstance(op, ast.Div):
                self.guard(node, f"{y} == 0.0", "sıfıra bölme")
            value = self.temp(t, f"{x} {FLOAT_OPS[type(op)]} {y}")
            self.guard(node, f"!__builtin_isfinite({value.code})", "sonlu olmayan f64 sonucu")
            return value
        if t not in INTEGERS or right.type not in INTEGERS:
            fail(node, "aritmetik ve bit işlemleri tam sayı gerektirir")
        if isinstance(op, (ast.LShift, ast.RShift)):
            bits = int(t[1:])
            y = self.temp(right.type, y).code
            self.guard(node, f"(uint64_t){y} >= {bits}", "geçersiz kaydırma miktarı")
            if isinstance(op, ast.RShift):
                return self.temp(t, f"{x} >> {y}")
            # Only shift unsigned, nonnegative values after checking the result.
            upper = limits(t)[1]
            self.guard(node, f"(uint64_t){x} > ({upper}ULL >> {y})", f"{t} sola kaydırma taşması")
            return self.temp(t, f"({self.types[t]})((uint64_t){x} << {y})")
        if t != right.type:
            fail(node, f"tip uyuşmazlığı: {t} ve {right.type}")
        if type(op) in CHECKED:
            return self.checked(node, t, CHECKED[type(op)], x, y)
        if type(op) in BITWISE:
            return self.temp(t, f"{x} {BITWISE[type(op)]} {y}")
        if isinstance(op, (ast.FloorDiv, ast.Mod)):
            return self.divmod(node, t, x, y, isinstance(op, ast.Mod))
        if isinstance(op, ast.Div):
            fail(node, "tam sayı bölmesi için // kullanın")
        fail(node, "desteklenmeyen aritmetik işlem")

    def divmod(self, node: ast.AST, t: str, x: str, y: str, mod: bool) -> Value:
        # Keep constant invalid operations out of C constant expressions.
        y = self.temp(t, y).code
        self.guard(node, f"{y} == 0", "sıfıra bölme")
        if t.startswith("u"):
            return self.temp(t, f"{x} {'%' if mod else '/'} {y}")
        # C truncates towards zero. Retak rounds towards minus infinity.
        # Neither / nor % may execute on INT_MIN and -1 in signed C.
        overflow = f"({x} == INT{t[1:]}_MIN && {y} == -1)"
        if mod:
            remainder = self.temp(t, f"{overflow} ? 0 : {x} % {y}")
            with self.block(f"if ({remainder.code} != 0 && (({x} < 0) != ({y} < 0)))"):
                self.emit(f"{remainder.code} += {y};")
            return remainder
        self.guard(node, overflow, f"{t} bölme taşması")
        quotient = self.temp(t, f"{x} / {y}")
        with self.block(f"if (({x} < 0) != ({y} < 0) && {x} % {y} != 0)"):
            self.emit(f"--{quotient.code};")
        return quotient

    def compare(self, node: ast.Compare, left: Value, right: Value) -> Value:
        op = COMPARE.get(type(node.ops[0]))
        t, x, y = left.type, left.code, right.code
        if op is None or (t not in NUMBERS and op not in ("==", "!=")):
            fail(node, "bu karşılaştırma desteklenmiyor")
        if t == "str":
            return self.temp("bool", f"strcmp({x}, {y}) {op} 0")
        if t not in NUMBERS and t != "bool":
            fail(node, "diziler ve kayıtlar doğrudan karşılaştırılamaz")
        return self.temp("bool", f"{x} {op} {y}")
