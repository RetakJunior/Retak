"""Reproducible Linux zipapp and VSIX packaging with the standard library."""

import json
import runpy
import stat
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "dist"
EDITOR = ROOT / "vscode"
PACKAGE = ROOT / "retaklang"
VERSION = runpy.run_path(str(PACKAGE / "__init__.py"))["__version__"]
EXTENSION = json.loads((EDITOR / "package.json").read_text(encoding="utf-8"))

MANIFEST = f"""<?xml version="1.0" encoding="utf-8"?>
<PackageManifest Version="2.0.0" xmlns="http://schemas.microsoft.com/developer/vsx-schema/2011">
  <Metadata>
    <Identity Language="en-US" Id="retak" Version="{EXTENSION["version"]}" Publisher="RetakJunior"/>
    <DisplayName>Retak</DisplayName>
    <Description xml:space="preserve">{escape(EXTENSION["description"])}</Description>
    <Categories>Programming Languages</Categories>
    <Properties>
      <Property Id="Microsoft.VisualStudio.Code.Engine" Value="^1.85.0"/>
    </Properties>
  </Metadata>
  <Installation><InstallationTarget Id="Microsoft.VisualStudio.Code"/></Installation>
  <Dependencies/>
  <Assets>
    <Asset Type="Microsoft.VisualStudio.Code.Manifest" Path="extension/package.json" Addressable="true"/>
    <Asset Type="Microsoft.VisualStudio.Services.Content.Details" Path="extension/README.md" Addressable="true"/>
    <Asset Type="Microsoft.VisualStudio.Services.Icons.Default" Path="extension/{EXTENSION["icon"]}" Addressable="true"/>
  </Assets>
</PackageManifest>
"""

CONTENT_TYPES = """<?xml version="1.0" encoding="utf-8"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
  <Default Extension="json" ContentType="application/json"/>
  <Default Extension="js" ContentType="application/javascript"/>
  <Default Extension="md" ContentType="text/markdown"/>
  <Default Extension="svg" ContentType="image/svg+xml"/>
  <Default Extension="png" ContentType="image/png"/>
  <Default Extension="vsixmanifest" ContentType="text/xml"/>
</Types>
"""


def put(archive, name, content, mode=0o644):
    info = zipfile.ZipInfo(str(name))
    info.external_attr = (stat.S_IFREG | mode) << 16
    archive.writestr(info, content, compress_type=zipfile.ZIP_DEFLATED)


def main():
    # The editor can ship patch releases independently of the compiler.
    if EXTENSION["version"].rsplit(".", 1)[0] != VERSION.rsplit(".", 1)[0]:
        raise ValueError("VS Code ve Retak sürümleri uyuşmuyor")
    OUT.mkdir(exist_ok=True)
    app = OUT / "retak.pyz"
    app.write_bytes(b"#!/usr/bin/env python3\n")
    with zipfile.ZipFile(app, "a") as archive:
        put(archive, "__main__.py", "from retaklang.cli import main\nraise SystemExit(main())\n")
        for file in sorted(PACKAGE.iterdir()):
            if file.suffix in (".py", ".h", ".gd", ".gdextension"):
                put(archive, file.relative_to(ROOT), file.read_bytes())
    app.chmod(0o755)
    vsix = OUT / "retak.vsix"
    with zipfile.ZipFile(vsix, "w") as archive:
        put(archive, "extension.vsixmanifest", MANIFEST)
        put(archive, "[Content_Types].xml", CONTENT_TYPES)
        put(archive, "extension/README.md", (EDITOR / "README.md").read_bytes())
        for icon in sorted((EDITOR / "icons").iterdir()):
            if icon.suffix in (".png", ".svg"):
                put(archive, "extension/icons/" + icon.name, icon.read_bytes())
        for file in sorted(EDITOR.iterdir()):
            if file.suffix in (".json", ".js"):
                if file.suffix == ".json":
                    json.loads(file.read_text(encoding="utf-8"))
                put(archive, "extension/" + file.name, file.read_bytes())
    name = f"Retak-{VERSION}-linux"
    bundle = OUT / f"{name}.zip"
    with zipfile.ZipFile(bundle, "w") as archive:
        put(archive, name + "/retak.pyz", app.read_bytes(), 0o755)
        put(archive, name + "/retak.vsix", vsix.read_bytes())
        put(archive, name + "/install.py", (ROOT / "tools/install.py").read_bytes())
        for file in [
            ROOT / "README.md",
            ROOT / "learn/forAI/README.md",
            EDITOR / "README.md",
            ROOT / "docs/DIL.md",
            ROOT / "docs/MASAUSTU.md",
            ROOT / "docs/WEB.md",
            ROOT / "docs/RETAK06.md",
            ROOT / "docs/OYUN.md",
            *sorted((ROOT / "examples/iki_ufuk").glob("*.gd")),
            ROOT / "examples/iki_ufuk/project.godot",
            ROOT / "examples/iki_ufuk/main.tscn",
            ROOT / "benchmarks/README.md",
            *sorted((ROOT / "examples").rglob("*.rtk")),
            *sorted((ROOT / "examples/web").glob("*.rtks")),
            *sorted((ROOT / "examples/web").glob("*.rtkjs")),
        ]:
            put(archive, name + "/" + str(file.relative_to(ROOT)), file.read_bytes())
    print(bundle)


if __name__ == "__main__":
    main()
