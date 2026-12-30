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
            ("if 1:\n    pass", "bool"),
            ("if True:\n    a = 2\nprint(a)", "tanımsız"),
            ("while True:\n    break\n    pass", "ulaşılamayan"),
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
            ("z = 4\ny = u8(1)\nz += y", "tip uyuşmazlığı"),
            ("if False:\n    unknown()", "bilinmeyen"),
            ("import os", "Import"),
            ("__import__('sys')", "bilinmeyen"),
            ("open('somewhere')", "bilinmeyen"),
            ("class T:\n    x: int\n    x: u8", "zaten tanımlı"),
            ("class T:\n    t: T", "bilinmeyen tip"),
            ("class T:\n    n: u32\nT(2).n = 1", "atamanın"),
            ("class T:\n    n: int\nt = T(1)\nprint(t.y)", "alanı yok"),
            ("def f(x):\n    pass", "parametresi"),
            ("def f(x: int) -> int:\n    if x > 0:\n        return x", "her yolda"),
            ("def f(x: int) -> bool:\n    return x", "bool"),
            ("def f():\n    return 5", "dönüş tipini"),
            ("def f():\n    pass\nf(2)", "0 argüman"),
            ("def print():\n    pass", "zaten tanımlı"),
            ("def main(n: int):\n    pass", "main parametre"),
            ("def main():\n    pass\nprint(1)", "üst düzey"),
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
