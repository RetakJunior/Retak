"""Produce a standalone release using the matching local Godot template."""

import os
import shutil
import subprocess
import tempfile
from pathlib import Path

from .game import godot

PRESET = """[preset.0]
name="Retak"
platform="{platform}"
runnable=true
export_filter="all_resources"
include_filter=""
exclude_filter="*.rtk"
script_export_mode=1

[preset.0.options]
custom_template/release="{template}"
binary_format/architecture="x86_64"
binary_format/embed_pck=false
application/modify_resources=false
"""
NOTICES = """extends SceneTree
func _init():
    var out = FileAccess.open(OS.get_environment("RETAK_LICENSES"),FileAccess.WRITE)
    out.store_line(Engine.get_license_text())
    for part in Engine.get_copyright_info():
        out.store_line(JSON.stringify(part))
    var licenses = Engine.get_license_info()
    for key in licenses:
        out.store_line(key)
        out.store_line(licenses[key])
    out.close()
    quit()
"""


def export(root, target):
    target = target or ("windows" if os.name == "nt" else "linux")
    windows = target == "windows"
    name = "windows_release_x86_64.exe" if windows else "linux_release.x86_64"
    template = Path(os.environ.get("RETAK_TEMPLATES", "")) / name
    custom = ""
    if template.is_file():
        custom = template.resolve().as_posix()
        if '"' in custom or "\n" in custom:
            raise ValueError("şablon yolunda geçersiz karakter")
    dest = root / "dist" / target
    if dest.exists() or dest.parent.is_symlink() or dest.is_symlink():
        raise ValueError(f"{dest} korunuyor. Yeni çıktı için önce eski paketi taşıyın")
    dest.parent.mkdir(exist_ok=True)
    lib = "game.dll" if windows else "game.so"
    engine = godot()

    def ignore(folder, names):
        return [
            n
            for n in names
            if n.startswith(".")
            or n in ("build", "dist", "export_presets.cfg")
            or n.endswith(".rtk")
            or (Path(folder) / n).is_symlink()
        ]

    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        stage = Path(tmp) / "project"
        out = Path(tmp) / "release"
        out.mkdir()
        shutil.copytree(root, stage, ignore=ignore)
        runtime = stage / "retak_runtime"
        runtime.mkdir()
        shutil.copyfile(root / ".retak/host.gd", runtime / "host.gd")
        for script in stage.rglob("*.gd"):
            source = script.read_text(encoding="utf-8")
            if "res://.retak/host.gd" in source:
                script.write_text(
                    source.replace("res://.retak/host.gd", "res://retak_runtime/host.gd"),
                    encoding="utf-8",
                )
        (stage / "export_presets.cfg").write_text(
            PRESET.format(platform="Windows Desktop" if windows else "Linux", template=custom),
            encoding="utf-8",
        )
        binary = out / ("game.exe" if windows else "game.x86_64")
        cmd = [engine, "--headless", "--path", str(stage)]
        subprocess.run([*cmd, "--import"], check=True)
        notices = Path(tmp) / "licenses.gd"
        notices.write_text(NOTICES, encoding="utf-8")
        subprocess.run(
            [*cmd, "--script", str(notices)],
            check=True,
            env=dict(os.environ, RETAK_LICENSES=str(out / "GODOT-LICENSES.txt")),
        )
        subprocess.run([*cmd, "--export-release", "Retak", str(binary)], check=True)
        if not all(
            p.is_file() and p.stat().st_size
            for p in (binary, binary.with_suffix(".pck"), out / "GODOT-LICENSES.txt")
        ):
            raise ValueError("Godot paketi eksik. 4.4.1 dışa aktarma şablonunu kontrol edin")
        shutil.copyfile(root / ".retak" / lib, out / lib)
        (out / "game.gdextension").write_text(
            '[configuration]\nentry_symbol="retak_init"\ncompatibility_minimum="4.4"\n'
            f'[libraries]\n{target}.x86_64="{lib}"\n',
            encoding="utf-8",
        )
        out.rename(dest)
    print(dest / binary.name)
    return 0
