import unittest

from retaklang.compiler import compile_source
from retaklang.model import CompileError


class CheckerTests(unittest.TestCase):
    def reject(self, code, reason):
        with self.assertRaisesRegex(CompileError, reason):
            compile_source(code)

    def test_invalid_programs(self):
        cases = [
            ("x: u8 = 256", "aralığı dışında"),
            ("x: u8 = -1", "aralığı dışında"),
            ("x = 9223372036854775808", "aralığı dışında"),
            ("x = True + 1", "tip uyuşmazlığı"),
            ("print(y)", "tanımsız"),
            ("d: i32", "başlatın"),
            ("x = 1\nx = False", "tip uyuşmazlığı"),
            ("x = 1\nx: int = 2", "zaten tanımlı"),
            ("if (1) {\n    pass\n}", "bool"),
            ("if (True) {\n    a = 2\n}\nprint(a)", "tanımsız"),
            ("while (True) {\n    break\n    pass\n}", "ulaşılamayan"),
            ("continue", "döngü dışında"),
            ("a = [True, 2]", "tip uyuşmazlığı"),
            ("a: u16[4] = [1, 2]", "tip uyuşmazlığı"),
            ("a: u8[0] = []", "uzunluğu"),
            ("a = [1] * 1000000", "64 KiB"),
            ("a = [1]\na[False] = 2", "indeks"),
            ("a = [1]\na[0] = True", "tip uyuşmazlığı"),
            ("print([1][0:1])", "Slice"),
            ("print(1 / 2)", "//"),
            ("print(1 < 2 < 3)", "and"),
            ("print(print(1))", "değer döndürmüyor"),
            ("a = len(1)", "len"),
            ('print("n=" + 42)', "tip uyuşmazlığı"),
            ('s = "text" - "t"', "birleştirmek"),
            ("str([1, 2])", "str için"),
            ("str(1, 2)", "1 argüman"),
            ("z = 4\ny = u8(1)\nz += y", "tip uyuşmazlığı"),
            ("if (False) {\n    unknown()\n}", "bilinmeyen"),
            ("import os", "Import"),
            ("__import__('sys')", "bilinmeyen"),
            ("open('somewhere')", "bilinmeyen"),
            ("class T {\n    x: int\n    x: u8\n}", "zaten tanımlı"),
            ("class T {\n    t: T\n}", "bilinmeyen tip"),
            ("class T {\n    n: u32\n}\nT(2).n = 1", "atamanın"),
            ("class T {\n    n: int\n}\nt = T(1)\nprint(t.y)", "alanı yok"),
            ("def f(x) {\n    pass\n}", "parametresi"),
            ("def f(x: int) -> int {\n    if (x > 0) {\n        return x\n    }\n}", "her yolda"),
            ("def f(x: int) -> bool {\n    return x\n}", "bool"),
            ("def f() {\n    return 5\n}", "dönüş tipini"),
            ("def f() {\n    pass\n}\nf(2)", "0 argüman"),
            ("def print() {\n    pass\n}", "zaten tanımlı"),
            ("def main(n: int) {\n    pass\n}", "main parametre"),
            ("def main() {\n    pass\n}\nprint(1)", "üst düzey"),
            ("return 2", "fonksiyon içinde"),
            ('s = "\\x00"', "NUL"),
            ('s = "\\ud800"', "UTF-8"),
        ]
        for code, reason in cases:
            with self.subTest(code=code):
                self.reject(code, reason)

    def test_unicode_columns(self):
        source = "gün = 5\nprint(gün, yanlış)"
        with self.assertRaises(CompileError) as caught:
            compile_source(source)
        diagnostic = caught.exception.display("örnek.rtk", source)
        self.assertIn("örnek.rtk:2:12:", diagnostic)
        self.assertEqual(diagnostic.splitlines()[-1], " " * 13 + "^")

    def test_syntax_error(self):
        self.reject("if True\n    pass", ".+")

    def test_type_boundaries(self):
        for width in (8, 16, 32, 64):
            for signed in (False, True):
                t = ("i" if signed else "u") + str(width)
                lo = -(1 << (width - 1)) if signed else 0
                hi = (1 << (width - signed)) - 1
                compile_source(f"x: {t} = {lo}\ny: {t} = {hi}")
                for n in (lo - 1, hi + 1):
                    self.reject(f"x: {t} = {n}", "aralığı dışında")

    def test_numeric_restrictions(self):
        self.reject("x = 1e999", "sonlu olmayan")
        self.reject("print(f64(9007199254740993))", "güvenli tam sayı")
        self.reject("print(1.0 % 2)", "f64")
        self.reject("x = 1\nprint(x + 2.5)", "tip uyuşmazlığı")
        self.reject("print(0x" + "F" * 10000 + ")", "aralığı dışında")

    def test_local_storage_limit(self):
        self.reject("\n".join(f"a{i} = [0] * 8192" for i in range(12)), "bütçe")

    def test_legacy_and_invalid_blocks(self):
        for source, hint in [
            ("if True:\n    pass", "if ("),
            ("if (True): pass", "if ("),
            ("for i in range(3):\n    print(i)", "for (i ="),
            ("while True:\n    break", "while ("),
            ("class Point:\n    x: int", "class Nokta {"),
            ("def f():\n    pass", "def f("),
            ("if True {}", "if ("),
            ("if (True) or (False) {}", "if ("),
            ("def f(): x {}", "def f("),
            ("class T {}", "alan"),
            ("if (True)\n print(1)", "if ("),
            ("if (True) { print(1)", "}"),
            ("if (True) { print(1) }}", "}"),
            ("else { print(1) }", "if"),
        ]:
            with self.subTest(source=source):
                with self.assertRaises(CompileError) as caught:
                    compile_source(source)
                self.assertIn(hint, str(caught.exception))

    def test_counted_loop_validation(self):
        for source, message in [
            ("for (i = 0; i < 5; i++) {}", "for"),
            ("for (i = 0, i++, ) {}", "for"),
            ("for (i = 0, j++, i < 5) {}", "aynı sayaç"),
            ("for (i, i++, i < 5) {}", "atama"),
            ("for (i = 0, i++, 5) {}", "bool"),
            ("for (i = 0.0, i++, i < 5) {}", "tam sayı"),
            ("for (i: u8 = 0, i += 256, i < 5) {}", "aralığı"),
            ("for (i = 0, i++, False) {} print(i)", "tanımsız"),
            ("for (i = 0, i += n, i < 5) { n = 1 }", "tanımsız"),
        ]:
            with self.subTest(source=source):
                self.reject(source, message)

    def test_original_columns_after_condition_operators(self):
        for source in [
            "gün = 2; if (gün = 2 and gün = yanlış) {}",
            "for (sayı = 1, sayı++, sayı =< yanlış) {}",
            "if (True) { print('ç'); print(yanlış) }",
            "if (True and\n    1 = yanlış) {}",
        ]:
            with self.subTest(source=source):
                with self.assertRaises(CompileError) as caught:
                    compile_source(source, "örnek.rtk")
                line = source.splitlines()[-1]
                expected = f"örnek.rtk:{len(source.splitlines())}:{line.index('yanlış') + 1}:"
                self.assertIn(expected, caught.exception.display("other", ""))
