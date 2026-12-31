import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from retaklang.compiler import compile_source
from retaklang.model import CompileError

ROOT = Path(__file__).resolve().parents[1]


class ReleaseTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory(prefix="Retak altı ")
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)

    def cli(self, *args, ok=True):
        result = subprocess.run(
            [sys.executable, ROOT / "retak", *args],
            cwd=self.root,
            check=False,
            text=True,
            capture_output=True,
            timeout=30,
        )
        self.assertEqual(result.returncode == 0, ok, result.stdout + result.stderr)
        return result

    def page(self, code):
        (self.root / "a.rtk").write_text("import retak.web as web\n" + code)
        self.cli("web", "build", "a.rtk")
        return (self.root / "build/site/index.html").read_text()

    def test_project(self):
        self.cli("init")
        self.cli("test")
        bad = self.root / "src/test_hesap.rtk"
        bad.write_text('assert False, "kontrol"')
        self.cli("init", ok=False)
        result = self.cli("test", ok=False)
        self.assertIn("test_hesap.rtk:1", result.stderr)
        self.assertIn("kontrol", result.stderr)

    def test_template(self):
        template = (ROOT / "examples/sablon/index.rtk").read_text().split("\n", 1)[1]
        for age, message in [(17, "Yaşınız yetersiz"), (20, "Giriş başarılı")]:
            html = self.page(template.replace("yas = 20", f"yas = {age}"))
            self.assertIn(message, html)
            self.assertEqual(html.count("<li>Ürün"), 5)
            self.assertIn("<li>Ürün 5</li>", html)

    def test_escape_and_context(self):
        html = self.page("""web.open {
?ad = "<script>&"
<style>
p { color: red }
</style>
<a href="/?q=5">?ad</a>
<script>if (x) { a = y ? 1 : 2 }</script>
<!-- ?bilinmeyen -->
}""")
        self.assertIn("&lt;script&gt;&amp;", html)
        self.assertIn('href="/?q=5"', html)
        self.assertIn("color: red", html)
        self.assertIn("y ? 1", html)
        with self.assertRaises(CompileError):
            compile_source('import retak.web as web\nweb.open {\n<a href="?url">a</a>\n}')

    def test_locations(self):
        with self.assertRaises(CompileError) as failure:
            compile_source("import retak.web as web\nweb.open {\n<p>?eksik</p>\n}")
        self.assertEqual(failure.exception.line, 3)
        with self.assertRaisesRegex(CompileError, "eksik"):
            compile_source("web.open {\n<p>Merhaba</p>")
        compile_source('print("""\nweb.open {\n""")')

    def test_copy_and_len(self):
        (self.root / "x.rtk").write_text("""a: list[int] = []
b = a.copy()
a.append(2)
c = a.copy()
a[0] = 3
print(len(b),c[0],a[0],len("Güneş🌙"))
""")
        self.assertEqual(self.cli("x.rtk").stdout, "0 2 3 6\n")
