import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class CliTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.cwd = Path(temp.name)
        self.source = self.cwd / "test file.rtk"
        self.source.write_text("def main() -> int {\n    print(arg(0))\n    return 7\n}\n")

    def invoke(self, *args, **env):
        return subprocess.run(
            [sys.executable, ROOT / "retak", *args],
            check=False,
            capture_output=True,
            cwd=self.cwd,
            timeout=20,
            text=True,
            env={**os.environ, **env},
        )

    def test_check_without_backend(self):
        self.assertEqual(self.invoke("check", self.source, CC="/missing").returncode, 0)
        self.source.write_text("x: u16 = -1")
        result = self.invoke("check", self.source)
        self.assertEqual(result.returncode, 1)
        self.assertIn("test file.rtk:1:10", result.stderr)
        self.assertNotIn("Traceback", result.stderr)

    def test_build_and_run(self):
        for args in ([self.source], ["run", self.source, "--"]):
            proc = self.invoke(*args, "-arg")
            self.assertEqual(proc.returncode, 7, proc.stderr)
            self.assertEqual(proc.stdout, "-arg\n")
        proc = self.invoke("build", self.source, "-O3", "-o", "bin/file")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        exe = self.cwd / "bin/file"
        self.assertTrue(os.access(exe, os.X_OK))
        contents = exe.read_bytes()
        self.assertNotEqual(
            self.invoke("build", self.source, "-o", exe, CC="/missing").returncode, 0
        )
        self.assertEqual(exe.read_bytes(), contents)

    def test_output_safety(self):
        saved = self.source.read_bytes()
        proc = self.invoke("emit-c", self.source, "-o", self.source)
        self.assertNotEqual(proc.returncode, 0)
        self.assertEqual(self.source.read_bytes(), saved)
        self.assertIn("int main(", self.invoke("emit-c", self.source).stdout)
        self.assertNotEqual(self.invoke("check", "wrong.py").returncode, 0)

    def test_examples(self):
        cases = {
            "asal": "Toplam 25",
            "sayac": "10\nAdet 91",
            "fibonacci": "55",
            "ortalama": "10",
            "renk": "16711680\n65280\n255",
            "merhaba": "Merhaba Retak!",
        }
        for name, output in cases.items():
            with self.subTest(name=name):
                proc = self.invoke(ROOT / "examples" / f"{name}.rtk")
                self.assertEqual(proc.returncode, 0, proc.stderr)
                self.assertIn(output, proc.stdout)
