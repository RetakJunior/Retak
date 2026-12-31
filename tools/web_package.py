"""Distribute static files, a Linux WSGI app, and editable sources without user data."""

import platform
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

from package import OUT, ROOT, VERSION


def main():
    if sys.platform != "linux" or platform.machine() != "x86_64":
        raise SystemExit("Hazır sunucu paketi Linux x86-64 gerektirir.")
    name = f"Retak-{VERSION}-web-linux-x86_64"
    OUT.mkdir(exist_ok=True)
    target = OUT / f"{name}.tar.gz"
    source = ROOT / "examples/web/index.rtk"
    with tempfile.TemporaryDirectory(dir=OUT) as temp:
        root = Path(temp)
        with tarfile.open(root / target.name, "w:gz") as bundle:
            for mode, folder in (("build", "site"), ("pack", "server")):
                subprocess.run(
                    [sys.executable, ROOT / "retak", "web", mode, source, "-o", root / folder],
                    check=True,
                )
                bundle.add(root / folder, f"{name}/{folder}")
            for file in sorted(source.parent.iterdir()):
                if file.suffix in (".rtk", ".rtks", ".rtkjs"):
                    bundle.add(file, f"{name}/src/{file.name}")
            bundle.add(ROOT / "docs/WEB.md", f"{name}/README.md")
            bundle.add(ROOT / "docs/RETAK06.md", f"{name}/RETAK06.md")
        (root / target.name).replace(target)
    print(target)


if __name__ == "__main__":
    main()
