"""Install the Retak dock in a Godot project without replacing its other plugins."""

import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

from .game import godot, resource

PLUGIN = "res://addons/retak/plugin.cfg"
CONFIG = """[plugin]
name="Retak Studio"
description="Retak oyun araçları"
author="RetakJunior"
version="0.8.0"
script="studio.gd"
"""


def enable(source):
    heading = "[editor_plugins]"
    section = re.search(r"(?m)^\[editor_plugins\]\s*$", source)
    if not section:
        return source.rstrip() + f'\n\n{heading}\n\nenabled=PackedStringArray("{PLUGIN}")\n'
    end = source.find("\n[", section.end())
    body = source[section.end() : end if end >= 0 else None]
    existing = re.search(r"(?m)^enabled\s*=\s*PackedStringArray\(([^)]*)\)", body)
    if existing:
        if f'"{PLUGIN}"' in existing[1]:
            return source
        index = section.end() + existing.end(1)
        entry = (", " if existing[1].strip() else "") + f'"{PLUGIN}"'
        return source[:index] + entry + source[index:]
    if "enabled" in body:
        raise ValueError("editor_plugins biçimi tanınmadı. Mevcut proje korundu")
    return (
        source[: section.end()]
        + f'\nenabled=PackedStringArray("{PLUGIN}")\n'
        + source[section.end() :]
    )


def install(root):
    cfg = root / "project.godot"
    plugin = root / "addons" / "retak"
    if cfg.is_symlink() or plugin.parent.is_symlink() or plugin.is_symlink():
        raise ValueError("editör için gerçek bir proje dizini gerekli")
    if plugin.exists() and not (plugin / ".retak-studio").is_file():
        raise ValueError(f"{plugin} başka bir eklentiye ait")
    source = cfg.read_text(encoding="utf-8")
    enabled = enable(source)
    plugin.mkdir(parents=True, exist_ok=True)
    files = {
        ".retak-studio": "0.8\n",
        "plugin.cfg": CONFIG,
        "studio.gd": resource("studio.gd"),
        "platform.gd": resource("platform.gd"),
    }
    with tempfile.TemporaryDirectory(dir=root / ".retak") as tmp:
        for name, data in files.items():
            new = Path(tmp) / name
            new.write_text(data, encoding="utf-8")
            new.replace(plugin / name)
        if source != enabled:
            new = Path(tmp) / cfg.name
            new.write_text(enabled, encoding="utf-8")
            new.replace(cfg)


def edit(root):
    engine = godot()
    install(root)
    env = dict(
        os.environ, RETAK_PYTHON=sys.executable, RETAK_ENTRY=str(Path(sys.argv[0]).resolve())
    )
    cmd = [engine, "--editor", "--path", str(root)]
    if (root / "main.tscn").is_file():
        cmd.append("res://main.tscn")
    return subprocess.run(cmd, env=env, check=False).returncode
