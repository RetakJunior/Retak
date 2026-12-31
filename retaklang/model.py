"""Source diagnostics and the types shared by the checker and C emitter."""

import ast
from dataclasses import dataclass
from typing import NoReturn


class CompileError(Exception):
    def __init__(
        self, message: str, line: int = 1, column: int = 0, origin: tuple[str, str] | None = None
    ):
        super().__init__(message)
        self.origin = origin
        self.line = line
        self.column = column  # AST columns count UTF-8 bytes.

    def display(self, filename: str, source: str) -> str:
        if self.origin and self.origin[0] != "<retak>":
            filename, source = self.origin
        lines = source.split("\n")
        raw = lines[self.line - 1] if 0 < self.line <= len(lines) else ""
        prefix = raw.encode()[: self.column].decode(errors="ignore")
        heading = f"{filename}:{self.line}:{len(prefix) + 1}: hata: {self}"
        if "tip uyuşmazlığı" in str(self):
            heading += "\n  İpucu: İlk atamanın tipine bakın veya açık dönüşüm kullanın."
        elif "tanımsız" in str(self):
            heading += "\n  İpucu: Adın yazımını ve tanımlandığı bloğu kontrol edin."
        if not raw:
            return heading
        return f"{heading}\n  {raw.expandtabs()}\n  {' ' * len(prefix.expandtabs())}^"


def fail(node: ast.AST, message: str) -> NoReturn:
    raise CompileError(message, node.lineno, node.col_offset, getattr(node, "origin", None))


@dataclass(frozen=True)
class Value:
    type: str
    code: str


@dataclass
class Function:
    node: ast.FunctionDef
    symbol: str
    params: list[tuple[str, str]]
    result: str


INTEGERS = {f"{sign}{n}" for sign in "iu" for n in (8, 16, 32, 64)}
NUMBERS = INTEGERS | {"f64"}
C_TYPES = {t: f"{'u' if t[0] == 'u' else ''}int{t[1:]}_t" for t in INTEGERS}
C_TYPES.update({"bool": "bool", "str": "rk_str", "void": "void", "f64": "double"})
ALIASES = {"int": "i64", "float": "f64"}
FILE_OPS = {"read_text": 1, "write_text": 2, "append_text": 2, "file_exists": 1}
BUILTINS = (
    set(FILE_OPS) | {"list", "print", "len", "range", "arg", "argc"} | set(C_TYPES) | set(ALIASES)
)


def limits(t: str) -> tuple[int, int]:
    width = int(t[1:])
    if t.startswith("u"):
        return 0, (1 << width) - 1
    half = 1 << (width - 1)
    return -half, half - 1


def integer(node: ast.expr) -> int | None:
    if isinstance(node, ast.Constant) and type(node.value) is int:
        return node.value
    if (
        isinstance(node, ast.UnaryOp)
        and isinstance(node.op, (ast.USub, ast.UAdd))
        and isinstance(node.operand, ast.Constant)
        and type(node.operand.value) is int
    ):
        return -node.operand.value if isinstance(node.op, ast.USub) else node.operand.value
    return None


def literal(node: ast.expr, number: int, t: str) -> Value:
    if t == "f64":
        if abs(number) > 2**53:
            fail(node, "f64 için güvenli tam sayı aralığı aşıldı")
        return Value(t, f"({float(number).hex()})")
    low, high = limits(t)
    if not low <= number <= high:
        what = str(number) if number.bit_length() <= 128 else "tam sayı"
        fail(node, f"{what} değeri {t} aralığı dışında ({low}..{high})")
    # C parses a leading minus separately. The magnitude of INT64_MIN
    # cannot be represented as a signed decimal literal.
    if number == -(1 << 63):
        code = "INT64_MIN"
    else:
        code = f"{number}{'ULL' if t.startswith('u') else 'LL'}"
    return Value(t, f"(({C_TYPES[t]}){code})")


def c_string(text: str) -> str:
    # Fixed-width octal escapes cannot absorb a following digit or form a
    # trigraph. The C compiler never sees source text as a format string.
    return (
        '"'
        + "".join(
            chr(b) if 32 <= b < 127 and b not in (34, 63, 92) else f"\\{b:03o}"
            for b in text.encode("utf-8")
        )
        + '"'
    )
