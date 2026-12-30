import subprocess
import tempfile
import textwrap
import unittest
from pathlib import Path

from retaklang.cli import native
from retaklang.compiler import compile_source


class NativeTests(unittest.TestCase):
    def build(self, source, opt="2"):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        exe = Path(tmp.name) / "out"
        native(compile_source(textwrap.dedent(source), "test.rtk"), exe, opt)
        return exe

    def invoke(self, exe, *args):
        return subprocess.run([exe, *args], check=False, capture_output=True, text=True, timeout=10)

    def output(self, source, *args):
        proc = self.invoke(self.build(source), *args)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(proc.stderr, "")
        return proc.stdout

    def test_numeric_guards_at_all_optimization_levels(self):
        code = """\
        n = int(arg(0))
        x: i64 = -9223372036854775808
        y: u64 = 18446744073709551615
        a: u16 = 65535
        b: u8 = 0
        data = [5, 6, 7]
        if (n = 0) {
            print(-x)
        } else if (n = 1) {
            print(x // -1)
        } else if (n = 2) {
            print(x // (n - 2))
        } else if (n = 3) {
            print(y + 1)
        } else if (n = 4) {
            a *= 2
        } else if (n = 5) {
            b -= 1
        } else if (n = 6) {
            print(u8(-n))
        } else if (n = 7) {
            print(i64(y))
        } else if (n = 8) {
            print(b << n)
        } else if (n = 9) {
            print(x >> -n)
        } else if (n = 10) {
            print(a << 1)
        } else if (n = 11) {
            print(data[-1])
        } else if (n = 12) {
            data[n] = 0
        } else if (n = 13) {
            data[n] += 1
        } else if (n = 14) {
            print(arg(n))
        } else if (n = 15) {
            for (i in range(0, n, 0)) {
                print(i)
            }
        } else if (n = 16) {
            assert False, "özel mesaj %s"
        } else if (n = 17) {
            print(1 % (n - 17))
        } else {
            print(x, y, x % -1, ~b, a >> 15)
        }
        """
        reasons = [
            "i64 taşması",
            "bölme taşması",
            "sıfıra bölme",
            "u64 taşması",
            "u16 taşması",
            "u8 taşması",
            "u8 taşması",
            "i64 taşması",
            "kaydırma miktarı",
            "kaydırma miktarı",
            "kaydırma taşması",
            "dizi sınırı",
            "dizi sınırı",
            "dizi sınırı",
            "argüman indeksi",
            "adımı sıfır",
            "özel mesaj %s",
            "sıfıra bölme",
        ]
        for opt in ("0", "2", "3"):
            exe = self.build(code, opt)
            for i, reason in enumerate(reasons):
                with self.subTest(opt=opt, i=i):
                    proc = self.invoke(exe, str(i))
                    self.assertEqual(proc.returncode, 1, proc)
                    self.assertIn(reason, proc.stderr)
                    self.assertRegex(proc.stderr, r"test\.rtk:\d+: Retak:")
            result = self.invoke(exe, "18")
            self.assertEqual(result.stdout, "-9223372036854775808 18446744073709551615 0 255 1\n")

    def test_signed_division_matches_python(self):
        out = self.output("""
            for (i in range(-128, 128)) {
                for (j in range(-128, 128)) {
                    if (j = 0 or (i = -128 and j = -1)) {
                        continue
                    }
                    x = i8(i)
                    y = i8(j)
                    print(x // y, x % y)
                }
            }
        """)
        expected = "".join(
            f"{i // j} {i % j}\n"
            for i in range(-128, 128)
            for j in range(-128, 128)
            if j != 0 and (i, j) != (-128, -1)
        )
        self.assertEqual(out, expected)

    def test_recursive_and_forward_calls(self):
        result = self.output("""
            def main() -> int {
                print(factorial(10), even(35))
                return 0
            }
            def factorial(n: int) -> int {
                if (n < 2) {
                    return 1
                }
                return n * factorial(n - 1)
            }
            def even(n: int) -> bool {
                return True if n == 0 else odd(n - 1)
            }
            def odd(n: int) -> bool {
                return False if n == 0 else even(n - 1)
            }
        """)
        self.assertEqual(result, "3628800 False\n")

    def test_short_circuit_and_call_order(self):
        result = self.output("""
            def trace(n: int) -> int {
                print(n)
                return n
            }
            def join(a: int, b: int) -> int {
                return a * 10 + b
            }
            print(join(trace(1), trace(2)))
            print(False and trace(3) > 1, True or trace(4) > 1)
            print(trace(5) if True else trace(6))
            print(1 if False else 2 if False else 3)
            print(argc() == 0 or int(arg(0)) == 0)
        """)
        self.assertEqual(result, "1\n2\n12\nFalse True\n5\n5\n3\nTrue\n")

    def test_records_arrays_and_value_semantics(self):
        result = self.output("""
            class Color {
                red: u8
                blue: u8
            }
            class Line {
                colors: Color[2]
                name: str
            }
            def change(x: Line) -> Color[2] {
                x.colors[0].red += 1
                return x.colors
            }
            a = Line([Color(1, 2)] * 2, "İz")
            b = change(a)
            b[1].blue = 9
            for (color in b) {
                print(color.red, color.blue)
            }
            print(a.name, a.colors[0].red, a.colors[1].blue)
            grid: i32[3][2] = [[0] * 3] * 2
            grid[0][2] = 42
            print(grid[0][2], grid[1][2], len(grid), len(grid[0]))
        """)
        self.assertEqual(result, "2 2\n1 9\nİz 1 2\n42 0 2 3\n")

    def test_loops(self):
        result = self.output("""
            end = 5
            for (i in range(end)) {
                end = 0
                if (i = 2) {
                    continue
                }
                print(i)
                i = 9
            }
            for (i in range(7, 0, -3)) {
                print(i)
            }
            for (i in range(u8(254), 255, 3)) {
                print(i)
            }
            for (i in range(i8(-126), -128, -3)) {
                print(i)
            }
            x = 3
            while (x > 0) {
                print(x)
                x -= 1
                if (x = 1) {
                    break
                }
            }
        """)
        self.assertEqual(result, "0\n1\n3\n4\n7\n4\n1\n254\n-126\n3\n2\n")

    def test_strings_and_arguments(self):
        output = self.output(
            r"""
            answer = arg(0)
            print(answer == "İyi 🐍", len(answer), argc(), int(arg(1)))
            print("%n %s ??/ \\ \" \nson")
            print()
        """,
            "İyi 🐍",
            "-42",
        )
        self.assertEqual(output, 'True 5 2 -42\n%n %s ??/ \\ " \nson\n\n')

    def test_strict_decimal_parsing(self):
        exe = self.build("print(u64(arg(0)))")
        for value in ("", " ", "-1", "1.1", "0x10", "23_", "+", "18446744073709551616"):
            with self.subTest(value=value):
                self.assertEqual(self.invoke(exe, value).returncode, 1)
        self.assertEqual(self.invoke(exe, "+18446744073709551615").stdout, "18446744073709551615\n")

    def test_float_operations(self):
        result = self.output("""
            def mean(a: float, b: f64) -> f64 {
                return (a + b) / 2.0
            }
            n = 3
            x = mean(float(n), 1.5)
            x *= 2
            print(x, -x, x >= 4, 4 < x, 1 + 0.5)
        """)
        self.assertEqual(result, "4.5 -4.5 True True 1.5\n")
        exe = self.build("""
            n = int(arg(0))
            if (n = 0) {
                print(1.0 / f64(n))
            } else if (n = 1) {
                print(1.0e308 * 10.0)
            } else {
                print(f64(n))
            }
        """)
        for case, error in (
            ("0", "sıfıra bölme"),
            ("1", "sonlu olmayan"),
            ("9007199254740993", "f64"),
        ):
            proc = self.invoke(exe, case)
            self.assertEqual(proc.returncode, 1)
            self.assertIn(error, proc.stderr)

    def test_call_budget(self):
        code = """
            def again(n: int) -> int {
                return repeat(n + 1)
            }
            def repeat(n: int) -> int {
                return again(n)
            }
            print(again(0))
        """
        for level in ("0", "3"):
            proc = self.invoke(self.build(code, level))
            self.assertEqual(proc.returncode, 1, proc)
            self.assertIn("çağrı bütçesi", proc.stderr)

    def test_unused_branch_does_not_fail(self):
        text = self.output("""
            print(42 if True else 1 // 0)
            print(True or 1 << -1 == 0)
            print(False and arg(0) == "x")
        """)
        self.assertEqual(text, "42\nTrue\nFalse\n")

    def test_retak_counted_loop(self):
        result = self.output("""
            adet = 0
            for (i = 10, i++, i =< 100) {
                if (i = 10) { print(i) }
                adet++
            }
            print(adet)
            i = 99
            for (i = 4, i--, i >= 0) {
                if (i = 3) { continue }
                if (i = 1) { break }
                print(i)
            }
            print(i)
            for (i = 5, i++, i < 0) { print(0) }
            print(i)
        """)
        self.assertEqual(result, "10\n91\n4\n2\n1\n5\n")

    def test_step_order_and_cleanup(self):
        result = self.output("""
            def trace(a: int, b: int) -> int { print(a); return b }
            for (
                i = trace(10, 0),
                i += trace(20, 2),
                i < trace(30, 4)
            ) {
                a: list[int] = [i]
                for (j = 1, j++, j =< 2) {
                    b = a.copy()
                    if (j = 1) { continue }
                    print(b.pop())
                }
                continue
            }
            for (i: u8 = 255, i++, True) { break }
            for (i = 5, i -= 2, i > 0) { print(i) }
        """)
        self.assertEqual(result, "10\n30\n0\n20\n30\n2\n20\n30\n5\n3\n1\n")

    def test_step_overflow(self):
        for step, initial in (("++", 255), ("--", 0)):
            for opt in ("0", "3"):
                with self.subTest(step=step, opt=opt):
                    exe = self.build(
                        f"for (i: u8 = {initial},\n i{step}, True) {{ continue }}", opt
                    )
                    proc = self.invoke(exe)
                    self.assertEqual(proc.returncode, 1, proc)
                    self.assertIn("test.rtk:2: Retak: u8 taşması", proc.stderr)

    def test_braces_comments_and_multiline_conditions(self):
        result = self.output("""
            # if (False) { ; }
            s = "{ =< = # ; }"
            i = 0
            while (i = 0) { i++ }
            if (i = 0) {}
            else if (i = 1 and  # = ignored }
                s = "{ =< = # ; }")
            {
            print(s, i) # } =<
            }
            else { print(0) }
        """)
        self.assertEqual(result, "{ =< = # ; } 1\n")
