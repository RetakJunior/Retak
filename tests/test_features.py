import os
import subprocess
import tempfile
import textwrap
import unittest
from pathlib import Path

from retaklang.cli import native
from retaklang.compiler import compile_source
from retaklang.model import CompileError


class FeatureTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory(prefix="Retak çalışma ")
        self.addCleanup(directory.cleanup)
        self.cwd = Path(directory.name)
        self.project = self.cwd / "kaynak"
        self.project.mkdir()
        self.entry = self.project / "main.rtk"

    def module(self, name, source):
        path = self.project / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(textwrap.dedent(source), encoding="utf-8")
        return path

    def compile(self, source, level="2"):
        code = compile_source(
            textwrap.dedent(source), str(self.entry), optimize=level in ("2", "3")
        )
        exe = self.cwd / f"test-{level}"
        native(code, exe, level)
        return exe

    def execute(self, exe, *args, error=None):
        result = subprocess.run(
            [exe, *args], cwd=self.cwd, text=True, capture_output=True, timeout=10, check=False
        )
        if error is None:
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stderr, "")
        else:
            self.assertEqual(result.returncode, 1, result)
            self.assertIn(error, result.stderr)
            self.assertNotIn("Sanitizer", result.stderr)
        return result.stdout

    def test_owned_strings(self):
        source = """
            def label(n: int) -> str {
                return "🦊 " + str(n)
            }
            words: list[str] = [label(42), "ç"]
            saved = words[0]
            words[0] += words.pop()
            assert saved == "🦊 42"
            assert len(words[0]) == 5
            s = "" + words[0] + ""
            s += s
            words.clear()
            assert s == "🦊 42ç🦊 42ç"
            for (i in range(100)) { s = label(i) + str(True) }
            print(str(s), str(False), str(1.25))
            print(str(u64(18446744073709551615)), str(-9223372036854775808))
        """
        for level in ("0", "3"):
            self.assertEqual(
                self.execute(self.compile(source, level)),
                "🦊 99True False 1.25\n18446744073709551615 -9223372036854775808\n",
            )

    def test_modules(self):
        self.module(
            "pkg/scale.rtk",
            """
            class Pair {
                x: int
                y: int
            }
            def product(p: Pair) -> int {
                return p.x * p.y
            }
        """,
        )
        self.module(
            "use.rtk",
            """
            from pkg.scale import Pair, product as times
            def product(p: Pair) -> int {
                return times(p) + 1
            }
        """,
        )
        prog = self.compile("""
            import pkg.scale
            import use as other
            from pkg.scale import Pair as Point
            p: Point = pkg.scale.Pair(3, 5)
            print(pkg.scale.product(p), other.product(p))
        """)
        self.assertEqual(self.execute(prog), "15 16\n")

    def test_module_errors(self):
        self.module("a.rtk", "import b")
        self.module("b.rtk", "import a")
        self.module("c.rtk", "def some() {\n    pass\n}")
        self.module("bad.rtk", 'write_text("no", "bad")')
        self.module("private.rtk", "def f() {\n    hidden()\n}")
        self.module("../escape.rtk", "def outside() {\n    pass\n}")
        (self.project / "external.rtk").symlink_to(self.cwd / "escape.rtk")
        for program, reason in [
            ("import a", "döngüsel"),
            ("import bad", "modül düzeyinde"),
            ("from c import *", "bulunamadı"),
            ("import c\nc.no()", "bulunamadı"),
            ("import c\nc = 3", "zaten"),
            ("import external", "bulunamadı"),
            ("import private\ndef hidden() {\n    pass\n}", "bilinmeyen"),
            ("import c\nsome()", "bilinmeyen"),
        ]:
            with self.subTest(program=program), self.assertRaisesRegex(CompileError, reason):
                compile_source(program, str(self.entry))
        self.assertFalse((self.cwd / "no").exists())

    def test_origin(self):
        bad = self.module("wrong.rtk", "def broken() {\n    print(missing)\n}")
        with self.assertRaises(CompileError) as caught:
            compile_source("import wrong", str(self.entry))
        self.assertIn(f"{bad}:2:11:", caught.exception.display("other", ""))
        self.module("wrong.rtk", "def broken() {\n    print(1 // 0)\n}")
        self.execute(self.compile("import wrong\nwrong.broken()"), error=f"{bad}:2:")

    def test_list_operations(self):
        program = self.compile("""
            def more(items: list[u32], n: u32) -> list[u32] {
                items.reserve(n)
                for (i in range(n)) {
                    items.append(i)
                }
                return items
            }
            a: list[u32] = []
            alias = more(a, 5)
            for (i in range(5, 10000)) {
                a.append(u32(i))
            }
            b = a.copy()
            a[0] = 3
            alias[1] += a.pop()
            print(len(a), a[0], alias[1], len(b), b[0])
            alias.clear()
            print(len(a))
            total: u64 = 0
            for (item in b) {
                total += u64(item)
            }
            print(total)
            words = list[str]()
            words.append("ok")
            print(words.pop())
        """)
        self.assertEqual(self.execute(program), "9999 3 10000 10000 0\n0\n49995000\nok\n")

    def test_managed_values(self):
        program = self.compile("""
            class Box {
                names: list[str]
                key: str
            }
            def make(path: str) -> Box {
                s = read_text(path)
                names: list[str] = [s, "ignored", s]
                return Box(names, s)
            }
            def name(b: Box) -> str {
                b.names[0] = b.names.pop()
                return b.names[0] if True else ""
            }
            write_text("v", "değer")
            boxes: list[Box] = []
            for (i in range(300)) {
                b = make("v")
                v = [b] * 2
                v[0] = v[1]
                boxes.append(v[0])
                b.key = "other"
                boxes[i].key = name(boxes[i])
            }
            a = boxes.copy()
            boxes.clear()
            print(a[290].key, a[299].names[0])
            nested: list[list[str]] = [a[5].names, ["x", "y"]]
            nested[0][1] = nested[1].pop()
            print(nested[0][1], len(nested[1]))
            x = nested.pop()
            x = x
            print(x.pop())
        """)
        self.assertEqual(self.execute(program), "değer değer\ny 1\nx\n")

    def test_reallocation_during_indexing(self):
        exe = self.compile("""
            def grow(items: list[int]) -> int {
                for (i in range(10000)) {
                    items.append(i)
                }
                return 42
            }
            a: list[int] = [7]
            a[0] += grow(a)
            print(a[0], a[0] + grow(a))
        """)
        self.assertEqual(self.execute(exe), "49 91\n")

    def test_list_failures(self):
        exe = self.compile("""
            a: list[int] = [1, 2]
            i = int(arg(0))
            if (i = 0) {
                a[1] = a.pop()
            } else if (i = 1) {
                print(a[-1])
            } else if (i = 2) {
                a[1] += a.pop()
            } else if (i = 3) {
                a.clear()
                a.pop()
            } else if (i = 4) {
                a.reserve(-1)
            } else if (i = 5) {
                for (x in a) {
                    a.clear()
                }
            } else {
                a.reserve(u64(18446744073709551615))
            }
        """)
        for i, reason in enumerate(
            ["sınır", "sınır", "sınır", "boş liste", "kapasite", "uzunluğu", "kapasite"]
        ):
            with self.subTest(i=i):
                self.execute(exe, str(i), error=reason)

    def test_static_rejections(self):
        for source in (
            "a: list[int] = [1, True]",
            "a: list[str] = []\na.append(42)",
            "a = list[unknown]()",
            "a: list[int] = []\na[0] = False",
            "a: list[u8] = []\na.append(256)",
            "a = [1]\na.pop()",
            "a: list[int] = []\na.clear(1)",
            "read_text(4)",
            'write_text("x", 12)',
        ):
            with self.subTest(source=source), self.assertRaises(CompileError):
                compile_source(source)

    def test_file_roundtrip(self):
        path = self.cwd / "Şehir verisi.txt"
        exe = self.compile("""
            p = arg(0)
            print(file_exists(p))
            write_text(p, "")
            print(file_exists(p), len(read_text(p)))
            write_text(p, "Merhaba 🌎")
            append_text(p, "!")
            s = read_text(p)
            write_text(p, "yeni")
            print(s, len(s), read_text(p))
        """)
        self.assertEqual(self.execute(exe, path), "False\nTrue 0\nMerhaba 🌎! 10 yeni\n")
        self.assertEqual(path.read_text(), "yeni")
        self.assertEqual(list(self.cwd.glob(".retak-*")), [])

    def test_files_and_invalid_text(self):
        path = self.cwd / "data"
        exe = self.compile("print(len(read_text(arg(0))))")
        self.execute(exe, path, error="data")
        for data in (
            b"nul\0byte",
            b"\xff",
            b"\xf0\x9f",
            b"\xed\xa0\x80",
            b"\xc0\x80",
            b"\xf4\x90\x80\x80",
        ):
            path.write_bytes(data)
            self.execute(exe, path, error="UTF-8")
        for size in (4096, 4097, 500000):
            path.write_bytes(b"x" * size)
            self.assertEqual(self.execute(exe, path), f"{size}\n")

    def test_symlinks_and_nonregular_files(self):
        target = self.cwd / "target"
        target.write_text("keep")
        link = self.cwd / "link"
        link.symlink_to(target)
        fifo = self.cwd / "fifo"
        os.mkfifo(fifo)
        for statement in (
            'write_text(arg(0), "x")',
            'append_text(arg(0), "x")',
            "read_text(arg(0))",
        ):
            exe = self.compile(statement)
            for path in (link, fifo, self.project):
                self.execute(exe, path, error="Retak:")
            self.assertEqual(target.read_text(), "keep")

    def test_reduction_proof_and_fallback(self):
        source = """
            total = u32(arg(0))
            n = u32(arg(1))
            for (i in range(n)) {
                x = i & 255
                total += x * x
            }
            print(total)
        """
        self.assertIn("UINT32_MAX -", compile_source(textwrap.dedent(source)))
        for level in ("0", "3"):
            exe = self.compile(source, level)
            for start, n in (
                (0, 60000),
                (2**32 - 1, 1),
                (2**32 - 2, 2),
                (2**32 - 1, 2),
                (0, 300000),
            ):
                result = start + sum((i & 255) ** 2 for i in range(n))
                with self.subTest(level=level, start=start, n=n):
                    if result >= 2**32:
                        self.execute(exe, str(start), str(n), error="taşması")
                    else:
                        self.assertEqual(self.execute(exe, str(start), str(n)), f"{result}\n")

    def test_bulk_append_preserves_aliases_and_prefix(self):
        source = """
            n = int(arg(0))
            a: list[int] = [99] * 2
            alias = a
            for (i in range(n)) {
                a.append(i ^ 7)
            }
            print(len(alias), a[0], alias.pop())
        """
        for level in ("0", "3"):
            exe = self.compile(source, level)
            for n in (-1, 0, 1, 50000):
                last = 99 if n < 1 else (n - 1) ^ 7
                self.assertEqual(self.execute(exe, str(n)), f"{max(n, 0) + 2} 99 {last}\n")
        self.execute(
            self.compile("""
            a: list[int] = []
            for (i in range(u64(18446744073709551615))) {
                a.append(0)
            }
        """),
            error="kapasite",
        )

    def test_dynamic_repeat(self):
        exe = self.compile("""
            n = int(arg(0))
            words: list[str] = ["merhaba"] * n
            print(len(words))
            if (n > 0) {
                print(words.pop())
            }
        """)
        self.assertEqual(self.execute(exe, "12"), "12\nmerhaba\n")
        self.assertEqual(self.execute(exe, "0"), "0\n")
        self.execute(exe, "-1", error="kapasite")

    def test_nested_allocations_on_fatal_exit(self):
        exe = self.compile("""
            write_text("v", "veri")
            x: list[list[str]] = []
            for (i in range(100)) {
                x.append([read_text("v")] * 3)
            }
            if (argc() = 0) {
                print(x[0][0])
            } else {
                read_text("missing")
            }
        """)
        self.assertEqual(self.execute(exe), "veri\n")
        self.execute(exe, "stop", error="missing")

    def test_counted_loop_module(self):
        path = self.module(
            "say.rtk",
            """\
            def son(n: u8) -> u8 {
                for (s: u8 = 0, s++, s =< n) {
                    if (s = 10) { return s }
                }
                return 0
            }
            """,
        )
        exe = self.compile("import say\nprint(say.son(9), say.son(255))")
        self.assertEqual(self.execute(exe), "0 10\n")
        self.module("say.rtk", "def son():\n    pass")
        with self.assertRaises(CompileError) as caught:
            self.compile("import say")
        self.assertIn(f"{path}:1:1:", caught.exception.display("other", ""))
        self.assertIn("def f(", str(caught.exception))
