import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from retaklang.compiler import compile_source
from retaklang.game import MARKER
from retaklang.model import CompileError

ROOT = Path(__file__).resolve().parents[1]
IMPORT = "import retak.game as g\n"
GODOT = os.getenv("GODOT") or shutil.which("godot4") or shutil.which("godot")


class GameTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="Retak oyun ")
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def cli(self, *args, success=True):
        result = subprocess.run(
            [sys.executable, ROOT / "retak", "game", *args],
            cwd=self.root,
            check=False,
            timeout=90,
            capture_output=True,
        )
        log = (result.stdout + result.stderr).decode("utf-8", "replace")
        self.assertEqual(result.returncode == 0, success, log)
        if success:
            self.assertNotIn("ERROR:", log)
        return log

    def test_target_and_vectors(self):
        code = compile_source(
            IMPORT
            + """
def physics(dt: float) {
    v: g.Vec3 = g.Vec3(1, 2, dt)
    n = g.node("Player")
    g.place2(n, g.Vec2(v.x, v.z))
}
"""
        )
        self.assertTrue(code.startswith(MARKER))
        self.assertNotIn("int main(", code)
        self.assertNotIn("retak_init", compile_source("print(7)"))

    def test_invalid_signatures_and_types(self):
        for text in [
            "def start() { print(1) }",
            "def physics(dt: int) { print(dt) }",
            "def physics(dt: float) -> int { return 1 }",
            "def physics(dt: float) { g.camera(3) }",
            'def physics(dt: float) { g.move2(g.node("A"), g.Vec3(1,2,3)) }',
            'def physics(dt: float) { g.place3(g.node("A"), g.Vec2(1,2)) }',
            'def physics(dt: float) { print(read_text("f")) }',
            'def physics(dt: float) { g.axis("a",1) }',
            "def physics(dt: float) { print(dt) }\ndef contact(a: int) { print(a) }",
            "print(1)\ndef physics(dt: float) { print(dt) }",
        ]:
            with self.subTest(text=text), self.assertRaises(CompileError):
                compile_source(IMPORT + text)

    def test_init_and_atomic_build(self):
        self.cli("init")
        self.cli("init", success=False)
        self.cli("build")
        target = self.root / ".retak" / ("game.dll" if os.name == "nt" else "game.so")
        compiled = target.read_bytes()
        self.assertTrue(compiled)
        (self.root / "main.rtk").write_text(IMPORT + "print(2)")
        self.cli("build", success=False)
        self.assertEqual(target.read_bytes(), compiled)

    @unittest.skipUnless(GODOT, "Godot not installed")
    def test_engine(self):
        for name, marker in [
            ("tests/game_smoke", "Retak contact True"),
            ("examples/iki_ufuk", "IKI_UFUK_OK"),
        ]:
            project = self.root / Path(name).name
            shutil.copytree(ROOT / name, project, ignore=shutil.ignore_patterns(".retak", ".godot"))
            log = self.cli("run", project, "--headless", "--test")
            self.assertIn(marker, log)

    @unittest.skipUnless(GODOT, "Godot not installed")
    def test_stale_node_error(self):
        self.cli("init")
        (self.root / "world.gd").write_text("""extends "res://.retak/host.gd"
func _ready():
    triggered.connect(func(_event): $Player.queue_free())
    super()
""")
        (self.root / "main.rtk").write_text(
            IMPORT
            + """def physics(dt: float) {
    p = g.node("Player")
    g.trigger("remove")
    assert not g.valid(p)
    g.position2(p)
}
"""
        )
        log = self.cli("run", "--headless", success=False)
        self.assertIn("main.rtk:6:", log)
        self.assertIn("silin", log)
