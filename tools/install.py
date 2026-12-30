"""Install the bundled Retak executable for the current user, offline."""

import argparse
import os
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description="Retak kullanıcı kurulumu")
    parser.add_argument("--vscode", action="store_true", help="VS Code uzantısını da kur")
    opts = parser.parse_args()
    if sys.version_info < (3, 11):
        parser.error("Python 3.11 veya üstü gerekli")
    here = Path(__file__).resolve().parent
    source = here / "retak.pyz"
    if not source.is_file():
        parser.error("Kurulum ZIP dosyasını açın ve içindeki install.py dosyasını kullanın.")
    code = shutil.which("code")
    if opts.vscode and not code:
        parser.error("VS Code için code komutu bulunamadı")
    folder = Path.home() / ".local" / "bin"
    folder.mkdir(parents=True, exist_ok=True)
    target = folder / "retak"
    if target.is_symlink() or (target.exists() and not zipfile.is_zipfile(target)):
        parser.error(f"Başka bir kurulumun üzerine yazılmadı: {target}")
    if target.exists():
        with zipfile.ZipFile(target) as old:
            if "retaklang/compiler.py" not in old.namelist():
                parser.error(f"Farklı bir dosyanın üzerine yazılmadı: {target}")
    with tempfile.TemporaryDirectory(dir=folder) as tmp:
        candidate = Path(tmp) / "retak"
        shutil.copyfile(source, candidate)
        candidate.chmod(0o755)
        test = Path(tmp) / "deneme.rtk"
        test.write_text(
            'for (i = 1, i++, i =< 1) { if (i = 1) { print("Retak hazır") } }\n', encoding="utf-8"
        )
        subprocess.run([candidate, "run", test], check=True, cwd=tmp)
        candidate.replace(target)
    print(target)
    if opts.vscode:
        subprocess.run([code, "--install-extension", here / "retak.vsix"], check=True)
    if str(folder) not in os.environ.get("PATH", "").split(os.pathsep):
        print('Komut için kabuk profilinize ekleyin: export PATH="$HOME/.local/bin:$PATH"')


if __name__ == "__main__":
    try:
        main()
    except (OSError, subprocess.CalledProcessError) as error:
        sys.exit(f"Kurulum hatası: {error}")
