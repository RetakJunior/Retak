"""Exercise the literal examples published in the English reference."""

import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from retaklang import __version__
from retaklang.stdlib import SIGNATURES

ROOT = Path(__file__).resolve().parents[1]
GUIDE = (ROOT / "learn/forAI/README.md").read_text(encoding="utf-8")


class ReferenceTests(unittest.TestCase):
    def test_coverage(self):
        self.assertIn(f"Retak {__version__}", GUIDE)
        for members in SIGNATURES.values():
            for name in members:
                self.assertIn(name + "(", GUIDE)

    def test_examples(self):
        with tempfile.TemporaryDirectory() as folder:
            def run(*args):
                return subprocess.check_output(
                    [sys.executable, ROOT / "retak", *args], cwd=folder, text=True, timeout=30
                )

            for section in GUIDE.split("\n## ")[1:]:
                title = section.splitlines()[0]
                blocks = re.findall(r"```(retak|rtks|rtkjs)\n(.*?)```", section, re.S)
                for i, (language, source) in enumerate(blocks):
                    with self.subTest(title=title, block=i):
                        if title == "Modules and imports" and i == 0:
                            Path(folder, "mathbox.rtk").write_text(source)
                            continue
                        web = "import retak.web" in source
                        name = "index.rtk" if web else "main.rtk"
                        if language != "retak":
                            name = "index." + language
                        Path(folder, name).write_text(source)
                        if web or language != "retak":
                            run("check", name)
                        elif "import retak.desktop" in source:
                            run("build", name, "-o", "desktop")
                        else:
                            output = run("run", name)
                            if title == "First program":
                                self.assertEqual(output, "Total 12\n")
            run("web", "build", "index.rtk", "-o", "site")
            self.assertIn("Fox 3", Path(folder, "site/index.html").read_text())
            self.assertIn("--paper", Path(folder, "site/index.css").read_text())
            self.assertIn("Night", Path(folder, "site/index.js").read_text())
