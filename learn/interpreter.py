"""Execute checked Retak ASTs inside a disposable WebAssembly worker."""

import ast
import contextlib
import html
import json
import math
import operator
import re
from pathlib import Path

from retaklang.compiler import Compiler
from retaklang.model import ALIASES, INTEGERS, CompileError, fail, limits
from retaklang.parser import CountedFor
from retaklang.program import Program

OPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.BitAnd: operator.and_,
    ast.BitOr: operator.or_,
    ast.BitXor: operator.xor,
    ast.LShift: operator.lshift,
    ast.RShift: operator.rshift,
    ast.Eq: operator.eq,
    ast.NotEq: operator.ne,
    ast.Lt: operator.lt,
    ast.Gt: operator.gt,
    ast.LtE: operator.le,
    ast.GtE: operator.ge,
    ast.USub: operator.neg,
    ast.Not: operator.not_,
    ast.Invert: operator.invert,
    ast.UAdd: operator.pos,
}


class Checker(Compiler):
    def expr(self, node, expected=None):
        result = super().expr(node, expected)
        node.rtype = result.type
        return result

    def location(self, node, checks):
        result = super().location(node, checks)
        node.rtype = result.type
        return result


class Return(Exception):
    pass


class Break(Exception):
    pass


class Continue(Exception):
    pass


class Array(list):
    pass


def copy(value):
    if isinstance(value, Array):
        return Array(map(copy, value))
    if isinstance(value, dict):
        return {k: copy(v) for k, v in value.items()}
    return value


def display(value):
    return format(value, ".17g") if isinstance(value, float) else str(value)


def checked(t, value, node):
    if t in INTEGERS:
        low, high = limits(t)
        if not low <= value <= high:
            fail(node, f"{t} taşması")
    if t == "f64" and not math.isfinite(value):
        fail(node, "sonlu olmayan sonuç")
    return value


class Machine:
    def __init__(self, program, args):
        self.program = program
        self.args = args
        self.files = {}
        self.output = []
        self.remaining = 65536
        self.cells = 150000
        self.db = None

    def allocate(self, count):
        self.cells -= count
        if count < 0 or self.cells < 0:
            raise ValueError("Playground bellek sınırı")

    def write(self, text):
        self.remaining -= len(text) + 1
        if self.remaining < 0:
            raise ValueError("Çıktı sınırı aşıldı")
        self.output.append(text)

    def place(self, n, env):
        if isinstance(n, ast.Name):
            return env, n.id
        base = self.expr(n.value, env)
        if isinstance(n, ast.Attribute):
            return base, n.attr
        index = self.expr(n.slice, env)
        if index < 0 or index >= len(base):
            fail(n, "indeks sınırı aşıldı")
        return base, index

    def binary(self, n, a, b, t):
        if isinstance(a, str) and isinstance(n.op, ast.Add):
            self.allocate(len(a) + len(b))
        if isinstance(n.op, (ast.LShift, ast.RShift)) and (
            not 0 <= b < int(t[1:]) or isinstance(n.op, ast.LShift) and a < 0
        ):
            fail(n, "geçersiz kaydırma")
        if isinstance(a, list):
            self.allocate(len(a) * b)
            return (Array if t in self.program.arrays else list)(copy(x) for x in a * b)
        if isinstance(n.op, (ast.FloorDiv, ast.Mod, ast.Div)) and not b:
            fail(n, "sıfıra bölme")
        return checked(t, OPS[type(n.op)](a, b), n)

    def expr(self, n, env):
        self.current = n
        t = getattr(n, "rtype", "")

        def get(node):
            return self.expr(node, env)

        if isinstance(n, ast.Constant):
            return float(n.value) if t == "f64" else n.value
        if isinstance(n, (ast.Name, ast.Subscript, ast.Attribute)):
            obj, key = self.place(n, env)
            return obj[key]
        if isinstance(n, ast.List):
            self.allocate(len(n.elts))
            return (Array if t in self.program.arrays else list)(copy(get(a)) for a in n.elts)
        if isinstance(n, ast.BinOp):
            return self.binary(n, get(n.left), get(n.right), t)
        if isinstance(n, ast.UnaryOp):
            value = OPS[type(n.op)](get(n.operand))
            if isinstance(n.op, ast.Invert) and t.startswith("u"):
                value &= limits(t)[1]
            return checked(t, value, n)
        if isinstance(n, ast.Compare):
            a = get(n.left)
            for op, other in zip(n.ops, n.comparators, strict=False):
                b = get(other)
                if not OPS[type(op)](a, b):
                    return False
                a = b
            return True
        if isinstance(n, ast.BoolOp):
            return (all if isinstance(n.op, ast.And) else any)(get(a) for a in n.values)
        if isinstance(n, ast.IfExp):
            return get(n.body if get(n.test) else n.orelse)
        if isinstance(n, ast.Call):
            if isinstance(n.func, ast.Subscript):
                return []
            if isinstance(n.func, ast.Attribute):
                base = get(n.func.value)
                args = [copy(get(a)) for a in n.args]
                name = n.func.attr
                if name == "append":
                    self.allocate(1)
                    return base.append(args[0])
                if name == "pop":
                    if not base:
                        fail(n, "boş listeden çıkarma")
                    return base.pop()
                if name == "clear":
                    return base.clear()
                if name == "reserve":
                    if not 0 <= args[0] <= 150000:
                        fail(n, "geçersiz kapasite")
                    return
                if name == "copy":
                    self.allocate(len(base))
                    return list(map(copy, base))
                fail(n, "bilinmeyen liste işlemi")
            args = [copy(get(a)) for a in n.args]
            self.current = n
            return self.call(n.func.id, args, n)
        fail(n, "Playground bu ifadeyi desteklemiyor")

    def call(self, name, args, node):
        if name in self.program.functions:
            fn = self.program.functions[name]
            env = {k: v for (k, _), v in zip(fn.params, args, strict=False)}
            try:
                self.block(fn.node.body, env)
            except Return as ret:
                return ret.args[0]
            return
        if name in self.program.records:
            return dict(zip(self.program.records[name], args, strict=False))
        if name == "print":
            return self.write(" ".join(map(display, args)) + "\n")
        if name == "len":
            return len(args[0])
        if name == "str":
            return display(args[0])
        if name == "range":
            return range(*args)
        if name == "argc":
            return len(self.args)
        if name == "arg":
            if not 0 <= args[0] < len(self.args):
                fail(node, "argüman bulunamadı")
            return self.args[args[0]]
        t = ALIASES.get(name, name)
        if t in INTEGERS:
            if isinstance(args[0], str) and not re.fullmatch(
                (r"[+]?" if t.startswith("u") else r"[+-]?") + "[0-9]+", args[0]
            ):
                fail(node, "geçersiz tam sayı")
            return checked(t, int(args[0]), node)
        if t == "f64":
            if type(args[0]) is int and abs(args[0]) > 2**53:
                fail(node, "f64 için güvenli tam sayı aralığı aşıldı")
            return float(args[0])
        if name in ("write_text", "append_text", "file_exists", "read_text"):
            path = args[0]
            if name == "file_exists":
                return path in self.files
            if name == "read_text":
                if path not in self.files:
                    fail(node, "dosya bulunamadı")
                return self.files[path]
            self.allocate(len(args[1]) + 1)
            self.files[path] = (self.files.get(path, "") if name == "append_text" else "") + args[1]
            return
        if name.startswith("@web."):
            if name == "@web.html":
                return self.write(args[0])
            if name in ("@web.text", "@web.show"):
                return self.write(html.escape(display(args[0])).replace("&#x27;", "&#39;"))
            return {
                "@web.is_static": True,
                "@web.method": "GET",
                "@web.path": "/",
                "@web.query": "",
                "@web.form": "",
                "@web.status": None,
            }[name]
        if name.startswith("@sqlite."):
            import sqlite3

            if not self.db:
                self.db = sqlite3.connect(":memory:")
                self.db.setlimit(sqlite3.SQLITE_LIMIT_LENGTH, 65536)
                self.db.setlimit(sqlite3.SQLITE_LIMIT_ATTACHED, 0)
                self.db.execute("PRAGMA max_page_count=256")
                self.db.set_authorizer(
                    lambda op, *_: (
                        sqlite3.SQLITE_DENY
                        if op in (sqlite3.SQLITE_PRAGMA, sqlite3.SQLITE_ATTACH)
                        else sqlite3.SQLITE_OK
                    )
                )
            cursor = self.db.execute(*args)
            if name == "@sqlite.query":
                if not cursor.description or len(cursor.description) != 1:
                    fail(node, "query tek sütun bekler")
                result = []
                for (item,) in cursor:
                    if item is None or len(result) >= 10000:
                        fail(node, "geçersiz SQL sonucu")
                    self.allocate(len(str(item)) + 1)
                    result.append(str(item))
                return result
            if cursor.description:
                fail(node, "satır döndüren sorguda query kullanın")
            return
        fail(node, "Bu işlem için yerel Retak kurulumu gerekli")

    def block(self, statements, env):
        for n in statements:
            self.current = n
            if isinstance(n, (ast.Assign, ast.AnnAssign, ast.AugAssign)):
                target = n.targets[0] if isinstance(n, ast.Assign) else n.target
                obj, key = self.place(target, env)
                if isinstance(n, ast.AugAssign):
                    obj[key] = self.binary(n, obj[key], self.expr(n.value, env), target.rtype)
                else:
                    obj[key] = copy(self.expr(n.value, env))
            elif isinstance(n, ast.Expr):
                self.expr(n.value, env)
            elif isinstance(n, ast.If):
                self.block(n.body if self.expr(n.test, env) else n.orelse, env)
            elif isinstance(n, ast.Assert):
                if not self.expr(n.test, env):
                    fail(n, n.msg.value if n.msg else "doğrulama başarısız")
            elif isinstance(n, ast.Return):
                raise Return(copy(self.expr(n.value, env)) if n.value else None)
            elif isinstance(n, ast.Break):
                raise Break()
            elif isinstance(n, ast.Continue):
                raise Continue()
            elif isinstance(n, (CountedFor, ast.While, ast.For)):
                with contextlib.suppress(Break):
                    self.loop(n, env)

    def loop(self, n, env):
        def body():
            with contextlib.suppress(Continue):
                self.block(n.body, env)

        if isinstance(n, ast.For):
            seq = copy(self.expr(n.iter, env))
            saved = env.copy()
            count = len(seq)
            for item in seq:
                if len(seq) != count:
                    fail(n, "liste uzunluğu değişti")
                env[n.target.id] = copy(item)
                body()
            if n.target.id in saved:
                env[n.target.id] = saved[n.target.id]
            return
        if isinstance(n, CountedFor):
            self.block([n.initial], env)
        while self.expr(n.test, env):
            body()
            if isinstance(n, CountedFor):
                self.block([n.step], env)


def run(payload):
    data = json.loads(payload)
    filename = data["entry"]
    machine = None
    try:
        if len(payload) > 100000 or len(data["files"]) > 20:
            raise ValueError("Proje sınırı aşıldı")
        for path, source in data["files"].items():
            if not re.fullmatch(r"[^\W\d]\w*\.rtk", path):
                raise ValueError("Geçersiz dosya adı")
            Path(path).write_text(source)
        source = data["files"][filename]
        program = Program(source, filename)
        if program.game:
            raise CompileError("Oyun için Godot ve yerel retak game run komutu gerekli")
        checker = Checker(program, optimize=False)
        checker.generate(filename)
        machine = Machine(program, data.get("args", []))
        if program.script:
            machine.block(program.script, {})
        elif "main" in program.functions:
            machine.call("main", [], None)
        return json.dumps({"output": "".join(machine.output), "web": "web" in checker.modules})
    except CompileError as exc:
        return json.dumps({"error": exc.display(filename, source), "line": exc.line})
    except Exception as exc:
        line = getattr(getattr(machine, "current", None), "lineno", 1)
        return json.dumps({"error": f"{filename}:{line}: hata: {exc}", "line": line})
