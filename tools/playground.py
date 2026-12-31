"""Build a self-hosted WASM worker. Pin downloads and cache outside published files."""

import hashlib
import json
import shutil
import tarfile
import urllib.request
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / "build" / "wasm-cache"
SITE = ROOT / "build" / "learn"


def fetch(url, digest):
    path = CACHE / digest
    if not path.exists() or hashlib.sha256(path.read_bytes()).hexdigest() != digest:
        with urllib.request.urlopen(url, timeout=120) as response:
            data = response.read()
        if hashlib.sha256(data).hexdigest() != digest:
            raise ValueError(f"Paket özeti eşleşmedi: {url}")
        path.write_bytes(data)
    return path


def build():
    CACHE.mkdir(parents=True, exist_ok=True)
    SITE.mkdir(parents=True, exist_ok=True)
    source = fetch(
        "https://registry.npmjs.org/pyodide/-/pyodide-0.27.7.tgz",
        "89d5d952675eb08e11286e52c7238f1248ce71726e896db9703e73bef23dc343",
    )
    with tarfile.open(source) as tar:
        for name in (
            "pyodide.js",
            "pyodide.asm.js",
            "pyodide.asm.wasm",
            "python_stdlib.zip",
            "pyodide-lock.json",
        ):
            (SITE / name).write_bytes(tar.extractfile("package/" + name).read())
    sql = json.loads((SITE / "pyodide-lock.json").read_text())["packages"]["sqlite3"]
    name = sql["file_name"]
    shutil.copyfile(
        fetch("https://cdn.jsdelivr.net/pyodide/v0.27.7/full/" + name, sql["sha256"]), SITE / name
    )
    with ZipFile(SITE / "compiler.zip", "w", ZIP_DEFLATED) as bundle:
        for path in (ROOT / "retaklang").iterdir():
            if path.suffix in (".py", ".h"):
                bundle.write(path, path.relative_to(ROOT))
        bundle.write(ROOT / "learn/interpreter.py", "interpreter.py")
    shutil.copyfile(ROOT / "learn/worker.js", SITE / "worker.js")
    shutil.copytree(ROOT / "learn/licenses", SITE / "licenses", dirs_exist_ok=True)
    shutil.copyfile(ROOT / "learn/OFFLINE.txt", SITE / "BASLA.txt")


if __name__ == "__main__":
    build()
