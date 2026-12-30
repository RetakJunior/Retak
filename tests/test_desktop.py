import os
import subprocess
import tempfile
import unittest
from ctypes.util import find_library
from pathlib import Path

from retaklang.cli import native
from retaklang.compiler import compile_source
from retaklang.desktop import MARKER
from retaklang.model import CompileError

IMPORT = "import retak.desktop as ui\n"


class DesktopTests(unittest.TestCase):
    def test_opt_in(self):
        for src in ("print(42)", IMPORT + "print(42)"):
            code = compile_source(src)
            self.assertNotIn("gtk_init_check", code)
            self.assertFalse(code.startswith(MARKER))
        for src in (
            "from retak.desktop import time_ms as now\nprint(now())",
            "import retak.desktop\nprint(retak.desktop.time_ms())",
            IMPORT + "print(ui.time_ms())",
        ):
            self.assertTrue(compile_source(src).startswith(MARKER))

    def test_local_module(self):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "view.rtk").write_text(
                IMPORT + "def paint() { ui.clear(0x112233) }", encoding="utf-8"
            )
            code = compile_source("import view\nview.paint()", str(Path(tmp) / "main.rtk"))
            self.assertIn("rk_ui_clear(", code)
            self.assertTrue(code.startswith(MARKER))

    def test_types(self):
        for source, reason in [
            ("ui.unknown()", "bulunamadı"),
            ("ui.window(1, 100, 200)", "str"),
            ("ui.window('title', 1)", "argüman"),
            ("ui.frame(True)", "i64"),
            ("ui.text(0, 0, 5, 20, 0)", "str"),
            ("ui.set_value(1, False)", "str"),
            ("ui.value('x')", "i64"),
            ("if (ui.mouse_x()) {}", "bool"),
            ("v = ui.close()", "değer döndürmüyor"),
        ]:
            with self.subTest(source=source), self.assertRaisesRegex(CompileError, reason):
                compile_source(IMPORT + source)

    @unittest.skipUnless(find_library("gtk-3"), "GTK 3 kurulu değil")
    def test_display_and_early_errors(self):
        src = (
            IMPORT
            + """
        n = int(arg(0))
        if (n = 0) { ui.frame(60) }
        if (n = 1) { ui.value(1) }
        if (n = 2) { ui.rect(0, 0, 12, 20, 0, 0) }
        ui.window("Test", n, 100)
        """
        )
        with tempfile.TemporaryDirectory() as tmp:
            exe = Path(tmp) / "demo"
            native(compile_source(src, "demo.rtk"), exe, "2")
            for n, reason in [
                (0, "önce desktop.window"),
                (1, "önce desktop.window"),
                (2, "önce desktop.window"),
                (-1, "genişliği"),
                (4097, "genişliği"),
                (640, "ekranı açılamadı"),
            ]:
                result = subprocess.run(
                    [exe, str(n)],
                    text=True,
                    capture_output=True,
                    check=False,
                    timeout=5,
                    env={**os.environ, "DISPLAY": "", "GDK_BACKEND": "x11"},
                )
                self.assertEqual(result.returncode, 1, result.stderr)
                self.assertIn(reason, result.stderr)
                self.assertIn("demo.rtk:", result.stderr)
                self.assertNotIn("Sanitizer", result.stderr)
