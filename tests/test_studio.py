import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from retaklang import game_template, studio
from retaklang.compiler import compile_source
from retaklang.model import CompileError

ROOT = Path(__file__).resolve().parents[1]
GODOT = os.getenv("GODOT") or shutil.which("godot4") or shutil.which("godot")


class StudioTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory(prefix="Retak Studio ")
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)

    def test_existing_plugins_preserved(self):
        before = '[editor_plugins]\nenabled=PackedStringArray("res://addons/other/plugin.cfg")\n'
        after = studio.enable(before + "[display]\nwindow/width=123\n")
        self.assertIn('"res://addons/other/plugin.cfg", "res://addons/retak/plugin.cfg"', after)
        self.assertTrue(after.endswith("[display]\nwindow/width=123\n"))
        self.assertEqual(studio.enable(after), after)
        self.assertEqual(
            studio.enable(studio.enable("config_version=5")), studio.enable("config_version=5")
        )

    def test_conflict_preserves_project(self):
        game_template.init(self.root)
        plugin = self.root / "addons/retak"
        plugin.mkdir(parents=True)
        with self.assertRaises(ValueError):
            studio.install(self.root)
        self.assertEqual(
            (self.root / "project.godot").read_text(), game_template.FILES["project.godot"]
        )

    def test_typed_scene_api(self):
        for call in [
            'game.animate("p",1)',
            "game.save_game(False)",
            "game.load_game(0)",
            'game.sound("x")',
            'game.text(1,"abc")',
            "game.on_wall(1)",
        ]:
            with self.subTest(call=call), self.assertRaises(CompileError):
                compile_source("import retak.game as game\ndef physics(dt: float) { " + call + " }")

    def run_program(self, *args, **env):
        proc = subprocess.run(
            args,
            cwd=self.root,
            timeout=120,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            check=False,
            env={**os.environ, **env},
        )
        log = proc.stdout.decode("utf-8", "replace")
        self.assertEqual(proc.returncode, 0, log)
        self.assertNotIn("ERROR:", log)
        return log

    @unittest.skipUnless(GODOT, "Godot not installed")
    def test_dock_and_undo(self):
        game_template.init(self.root)
        self.run_program(sys.executable, ROOT / "retak", "game", "build")
        studio.install(self.root)
        studio.install(self.root)
        log = self.run_program(
            GODOT,
            "--headless",
            "--editor",
            "--path",
            self.root,
            "res://main.tscn",
            "--quit-after",
            "550",
            RETAK_STUDIO_TEST="1",
            RETAK_ENTRY=str(ROOT / "retak"),
            RETAK_PYTHON=sys.executable,
        )
        self.assertIn("STUDIO_OK", log)

    @unittest.skipUnless(GODOT and os.getenv("RETAK_TEMPLATES"), "export templates missing")
    def test_export_and_restart(self):
        project = self.root / "mill"
        shutil.copytree(
            ROOT / "examples/iki_ufuk",
            project,
            ignore=shutil.ignore_patterns(".retak", ".godot", "dist"),
        )
        self.run_program(sys.executable, ROOT / "retak", "game", "export", project)
        binary = project / "dist" / ("windows/game.exe" if os.name == "nt" else "linux/game.x86_64")
        self.assertTrue((binary.parent / "GODOT-LICENSES.txt").stat().st_size > 1024)
        cmd = [binary, "--headless", "--fixed-fps", "60", "--quit-after", "700", "--", "--test"]
        self.assertIn("IKI_UFUK_OK", self.run_program(*cmd))
        self.assertIn("RELOAD_OK", self.run_program(*cmd, "--verify-checkpoint"))
