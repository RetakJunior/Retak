import io
import os
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from pathlib import Path
from urllib.parse import urlencode

from retaklang.assets import javascript, stylesheet
from retaklang.cli import native
from retaklang.compiler import compile_source
from retaklang.model import CompileError
from retaklang.web import Preview
from retaklang.wsgi import Application

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "examples/web/index.rtk"


def request(app, method="GET", path="/", data=b"", **extra):
    environ = {
        "REQUEST_METHOD": method,
        "PATH_INFO": path,
        "wsgi.input": io.BytesIO(data),
        "wsgi.url_scheme": "http",
        "HTTP_HOST": "localhost:8000",
        "HTTP_ORIGIN": "http://localhost:8000",
        "CONTENT_TYPE": "application/x-www-form-urlencoded",
        "CONTENT_LENGTH": str(len(data)),
        **extra,
    }
    answer = []
    body = b"".join(app(environ, lambda status, headers: answer.extend([status, dict(headers)])))
    return int(answer[0][:3]), answer[1], body.decode()


class WebTests(unittest.TestCase):
    def test_styles(self):
        src = """@theme default { $ink: #222; }
        @theme night { $ink: white; }
        /* $missing } */ .x { color: $ink; content: "$untouched"; }"""
        css = stylesheet(src, "a.rtks")
        self.assertIn("--ink: #222", css)
        self.assertIn(':root[data-theme="night"]', css)
        self.assertIn("color: var(--ink)", css)
        self.assertIn('"$untouched"', css)
        for bad in ("p {", "a { color:$x }", "/*", "}", "@theme a { $x: 1; $x: 2; }"):
            with self.subTest(bad=bad), self.assertRaises(CompileError):
                stylesheet(bad, "a.rtks")

    def test_client_language(self):
        js = javascript('on("a", "input") { text("b", value("a")) }', "a.rtkjs")
        self.assertIn(".textContent", js)
        self.assertNotIn("innerHTML", js)
        for bad in ('on("x", "click") { eval("x") }', "print(1)", 'on("a", "bad") {}'):
            with self.subTest(bad=bad), self.assertRaises(CompileError):
                javascript(bad, "a.rtkjs")

    def test_static_checks(self):
        for bad in [
            'web.html(web.form("note"))',
            'sql.execute(web.query("q"), [])',
            'sql.query("SELECT ?", [1])',
            'web.status("200")',
            'web.html("ok"); print("x")',
            "web.text(10)",
        ]:
            with self.subTest(bad=bad), self.assertRaises(CompileError):
                compile_source("import retak.web as web\nimport retak.sqlite as sql\n" + bad)

    def test_sqlite(self):
        source = """import retak.sqlite as db
db.execute("CREATE TABLE t (v TEXT)", [])
db.execute("INSERT INTO t VALUES (?)", ["Gökyüzü"])
items = db.query("SELECT v FROM t WHERE v = ?", ["Gökyüzü"])
db.execute("DELETE FROM t", [])
print(items.pop())
n = int(arg(0))
if (n = 1) { db.query("SELECT ?", []) }
if (n = 2) { db.query("SELECT 1,2", []) }
if (n = 3) { db.query("SELECT 1; SELECT 2", []) }
if (n = 4) { db.query("SELECT NULL", []) }
if (n = 5) { db.query("SELECT char(0)", []) }
"""
        with tempfile.TemporaryDirectory() as folder:
            exe = Path(folder) / "db"
            native(compile_source(source), exe, "3")
            for n, err in enumerate(["", "parametre", "tek sütun", "tek bir", "NULL", "geçersiz"]):
                proc = subprocess.run(
                    [exe, str(n)],
                    env={**os.environ, "RETAK_DATABASE": ":memory:"},
                    capture_output=True,
                    text=True,
                    timeout=10,
                    check=False,
                )
                self.assertEqual(proc.returncode, int(bool(err)), proc.stderr)
                self.assertEqual(proc.stdout, "Gökyüzü\n")
                self.assertIn(err, proc.stderr)
                self.assertNotIn("Sanitizer", proc.stderr)

    def test_reload_and_query(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            entry = root / "home.rtk"
            entry.write_text('import retak.web as w\nw.text(w.query("q"))')
            preview = Preview(entry, root, root / "notes.db", native)
            self.assertTrue(request(preview, QUERY_STRING="q=%3C%26")[2].startswith("&lt;&amp;"))
            entry.write_text('import retak.web as w\nw.html("yenilendi")')
            self.assertEqual(request(preview, path="/_retak/revision")[2], "2")
            self.assertTrue(request(preview)[2].startswith("yenilendi"))


class SiteTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory(prefix="Retak web ")
        cls.addClassCleanup(temp.cleanup)
        cls.root = Path(temp.name)
        for mode in ("build", "pack"):
            subprocess.run(
                [sys.executable, ROOT / "retak", "web", mode, SITE, "-o", mode],
                cwd=cls.root,
                capture_output=True,
                check=True,
                timeout=30,
            )

    def setUp(self):
        self.db = self.root / f"{self._testMethodName}.sqlite3"
        self.app = Application(self.root / "pack", self.db)

    def test_static(self):
        folder = self.root / "build"
        self.assertEqual(
            {p.name for p in folder.iterdir()}, {"index.html", "index.css", "index.js"}
        )
        self.assertIn('id="preview"', (folder / "index.html").read_text())
        self.assertNotIn('type="submit"', (folder / "index.html").read_text())
        self.assertIn("var(--ink)", (folder / "index.css").read_text())
        self.assertIn("addEventListener", (folder / "index.js").read_text())

    def test_dynamic(self):
        status, headers, body = request(self.app)
        self.assertEqual(status, 200)
        self.assertIn("Gözlemi kaydet", body)
        self.assertIn("default-src 'none'", headers["Content-Security-Policy"])
        note = """İstanbul <b>O'Brien & "Ay"</b> 🌙"""
        result = request(self.app, "POST", data=urlencode({"note": note}).encode())
        self.assertEqual(result[:1], (303,))
        self.assertEqual(result[1]["Location"], "/")
        with closing(sqlite3.connect(self.db)) as db:
            self.assertEqual(db.execute("SELECT body FROM notes").fetchall(), [(note,)])
        again = Application(self.root / "pack", self.db)
        page = request(again)[2]
        self.assertIn("İstanbul &lt;b&gt;O&#39;Brien &amp; &quot;Ay&quot;&lt;/b&gt; 🌙", page)
        self.assertNotIn("<b>O'Brien", page)
        self.assertEqual(request(again, "HEAD")[2], "")
        for path in ("/index.rtk", "/app.py", "/handler", "/data.sqlite3", "/other"):
            self.assertEqual(request(again, path=path)[0], 404)
        self.assertIn("text/css", request(again, path="/index.css")[1]["Content-Type"])

    def test_validation(self):
        for body, kwargs, expected in [
            (b"note=x", {"HTTP_ORIGIN": "https://example.org"}, 403),
            (b"note=x", {"CONTENT_TYPE": "text/plain"}, 415),
            (b"note=%FF", {}, 400),
            (b"note=%00", {}, 400),
            (b"note=%zz", {}, 400),
            (b"note=x&note=y", {}, 400),
            (b"note=", {}, 422),
            (b"note=" + b"x" * 241, {}, 422),
            (b"x" * 32769, {}, 413),
        ]:
            with self.subTest(status=expected):
                self.assertEqual(request(self.app, "POST", data=body, **kwargs)[0], expected)
        self.assertEqual(request(self.app, "DELETE")[0], 405)
        self.assertEqual(request(self.app, QUERY_STRING="a" * 8193)[0], 414)
        self.assertIn("Henüz kayıt yok", request(self.app)[2])

    def test_parallel(self):
        def post(i):
            return request(self.app, "POST", data=f"note=Saturn{i}".encode())[0]

        with ThreadPoolExecutor(max_workers=4) as pool:
            self.assertEqual(list(pool.map(post, range(8))), [303] * 8)
        self.assertEqual(request(self.app)[2].count("<li>Saturn"), 8)
