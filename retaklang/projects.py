"""Small local projects. No dependency downloads or shell execution."""

import subprocess
import sys
import tempfile
from pathlib import Path

from .compiler import compile_source
from .model import CompileError

START = {
    "src/main.rtk": "import hesap\nprint(hesap.kare(6))\n",
    "src/hesap.rtk": "def kare(n: int) -> int {\n    return n * n\n}\n",
    "src/test_hesap.rtk": 'import hesap\nassert hesap.kare(6) == 36, "6 × 6 yanlış"\n',
    "tests/test_baslangic.rtk": 'assert len("İstanbul") == 8\n',
    "README.md": "# Retak projesi\n\n`retak run src/main.rtk` · `retak test`\n",
}


def init(root):
    for name in START:
        path = root / name
        if path.exists() or path.is_symlink() or path.parent.is_symlink():
            raise ValueError(f"{path} korunuyor. Boş bir dizin seçin.")
    for name, data in START.items():
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("x", encoding="utf8") as file:
            file.write(data)
    print(f"{root} hazır. Projede retak run src/main.rtk ve retak test çalıştırın.")
    return 0


def tests(root, native):
    paths = (
        [root]
        if root.is_file()
        else sorted(
            p
            for folder in (root, root / "src", root / "tests")
            if not folder.is_symlink()
            for p in folder.glob("test_*.rtk")
            if not p.is_symlink()
        )
    )
    if not paths:
        raise ValueError("test_*.rtk bulunamadı. Proje dizininde retak test çalıştırın.")
    failures = 0
    for path in paths:
        if path.suffix != ".rtk":
            raise ValueError("test dosyası .rtk olmalı")
        source = path.read_text(encoding="utf8")
        try:
            code = compile_source(source, str(path.resolve()))
            with tempfile.TemporaryDirectory() as folder:
                binary = Path(folder) / "test"
                native(code, binary, "2")
                subprocess.run([binary], cwd=folder, timeout=30, check=True)
            print(f"✓ {path}")
            continue
        except CompileError as exc:
            print(exc.display(str(path), source), file=sys.stderr)
        except (ValueError, OSError, subprocess.SubprocessError) as exc:
            print(f"✗ {path}: {exc}", file=sys.stderr)
        failures += 1
    print(f"{len(paths) - failures}/{len(paths)} test dosyası geçti.")
    return int(bool(failures))
