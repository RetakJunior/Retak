import json
import os
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

from retaklang import __version__

ROOT = Path(__file__).resolve().parents[1]


class PackageTests(unittest.TestCase):
    def test_editor_assets(self):
        subprocess.run([sys.executable, ROOT / "tools/package.py"], check=True, capture_output=True)
        with zipfile.ZipFile(ROOT / "dist/retak.vsix") as vsix:
            manifest = json.loads(vsix.read("extension/package.json"))
            xml = ET.fromstring(vsix.read("extension.vsixmanifest"))
            self.assertEqual(xml.find(".//{*}Identity").get("Version"), manifest["version"])
            assets = {a.get("Type"): a.get("Path") for a in xml.findall(".//{*}Asset")}
            readme = assets["Microsoft.VisualStudio.Services.Content.Details"]
            self.assertEqual(vsix.read(readme), (ROOT / "vscode/README.md").read_bytes())
            logo = assets["Microsoft.VisualStudio.Services.Icons.Default"]
            self.assertEqual(logo, "extension/" + manifest["icon"])
            self.assertTrue(vsix.read(logo).startswith(b"\x89PNG\r\n\x1a\n"))

            languages = manifest["contributes"]["languages"]
            icons = {ext: lang["icon"] for lang in languages for ext in lang["extensions"]}
            self.assertEqual(set(icons), {".rtk", ".rtks", ".rtkjs"})
            for theme in ("light", "dark"):
                images = set()
                for icon in icons.values():
                    data = vsix.read("extension/" + icon[theme].removeprefix("./"))
                    self.assertEqual(ET.fromstring(data).tag, "{http://www.w3.org/2000/svg}svg")
                    images.add(data)
                self.assertEqual(len(images), 3)

    def test_offline_install(self):
        with tempfile.TemporaryDirectory(prefix="Retak test ") as folder:
            home = Path(folder)
            env = {**os.environ, "HOME": folder, "PATH": f"{home}/.local/bin:{os.environ['PATH']}"}

            def run(*args, check=True):
                return subprocess.run(
                    args, cwd=home, env=env, check=check, text=True, capture_output=True, timeout=30
                )

            run(sys.executable, ROOT / "tools/package.py")
            name = f"Retak-{__version__}-linux"
            with zipfile.ZipFile(ROOT / "dist" / f"{name}.zip") as bundle:
                bundle.extractall(home)
            with zipfile.ZipFile(home / name / "retak.vsix") as vsix:
                manifest = json.loads(vsix.read("extension/package.json"))
                self.assertEqual(manifest["version"].rsplit(".", 1)[0], __version__.rsplit(".", 1)[0])
                path = manifest["contributes"]["snippets"][0]["path"]
                snippets = json.loads(vsix.read("extension/" + path.removeprefix("./")))
                self.assertIn("for", [item["prefix"] for item in snippets.values()])
                self.assertIn("pencere", [item["prefix"] for item in snippets.values()])
                self.assertIn("web", [item["prefix"] for item in snippets.values()])
                self.assertIn(
                    "retak.preview", [c["command"] for c in manifest["contributes"]["commands"]]
                )
                language = json.loads(vsix.read("extension/language.json"))
                self.assertIn(["{", "}"], language["brackets"])
            installer = home / name / "install.py"
            run(sys.executable, installer)
            self.assertEqual(run("retak", "--version").stdout.strip(), f"Retak {__version__}")
            for app in ("liste", "yilan"):
                example = home / name / f"examples/masaustu/{app}.rtk"
                self.assertIn("gtk_init_check", run("retak", "emit-c", example).stdout)
            web = home / name / "examples/web/index.rtk"
            run("retak", "check", web.with_suffix(".rtks"))
            run("retak", "check", web.with_suffix(".rtkjs"))
            run("retak", "web", "build", web, "-o", "Web örneği")
            self.assertIn("Gökyüzü", (home / "Web örneği/index.html").read_text())
            example = home / name / "examples/moduller/main.rtk"
            self.assertIn("Kalan 5", run("retak", "run", example).stdout)
            run("retak", "build", example, "-o", "my app")
            self.assertIn("Son kare 25", run("./my app").stdout)
            run(sys.executable, installer)
            target = home / ".local/bin/retak"
            target.write_text("unrelated")
            self.assertNotEqual(run(sys.executable, installer, check=False).returncode, 0)
            self.assertEqual(target.read_text(), "unrelated")
