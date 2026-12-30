"""Package the two Linux programs with executable bits and their Retak sources."""

import platform
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

from package import OUT, ROOT, VERSION


def main():
    if sys.platform != "linux" or platform.machine() != "x86_64":
        raise SystemExit("Hazır masaüstü paketi Linux x86-64 gerektirir.")
    name = f"Retak-{VERSION}-masaustu-linux-x86_64"
    OUT.mkdir(exist_ok=True)
    target = OUT / f"{name}.tar.gz"
    with tempfile.TemporaryDirectory(dir=OUT) as tmp:
        bundle = Path(tmp) / target.name
        with tarfile.open(bundle, "w:gz") as archive:
            for app in ("liste", "yilan"):
                source = ROOT / "examples/masaustu" / f"{app}.rtk"
                binary = Path(tmp) / app
                subprocess.run(
                    [sys.executable, ROOT / "retak", "build", "-O3", source, "-o", binary],
                    check=True,
                )
                archive.add(binary, f"{name}/{app}")
                archive.add(source, f"{name}/{source.name}")
            archive.add(ROOT / "docs/MASAUSTU.md", f"{name}/README.md")
        bundle.replace(target)
    print(target)


if __name__ == "__main__":
    main()
