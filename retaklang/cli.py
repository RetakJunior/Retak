"""Command line interface. No shell interpolation and no Python execution of .rtk files."""

import argparse
import os
import shlex
import subprocess
import sys
import tempfile
from pathlib import Path

from . import __version__, game, projects, web
from .compiler import compile_source
from .desktop import LIBRARIES, MARKER
from .model import CompileError
from .stdlib import SQLITE


def options(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="retak", description="Retak yerel kod derleyicisi")
    parser.add_argument("-V", "--version", action="version", version=f"Retak {__version__}")
    commands = parser.add_subparsers(dest="command", required=True)
    web.configure(commands)
    game.configure(commands)
    for name, help_text in (("init", "örnek proje oluştur"), ("test", "test dosyalarını çalıştır")):
        cmd = commands.add_parser(name, help=help_text)
        cmd.add_argument("root", type=Path, nargs="?", default=Path("."))
    for name, help_text in (
        ("run", "derle ve çalıştır"),
        ("build", "yerel çalıştırılabilir dosya oluştur"),
        ("check", "sözdizimini ve tipleri denetle"),
        ("emit-c", "C11 kaynak kodunu göster veya kaydet"),
    ):
        cmd = commands.add_parser(name, help=help_text)
        cmd.add_argument("source", type=Path, metavar="DOSYA.rtk")
        if name in ("build", "emit-c"):
            cmd.add_argument("-o", "--output", type=Path, help="çıktı dosyası")
        if name in ("build", "run"):
            cmd.add_argument(
                "-O", choices=["0", "1", "2", "3"], default="2", help="optimizasyon düzeyi"
            )
        if name == "run":
            cmd.add_argument("args", nargs=argparse.REMAINDER, help="program argümanları")
    if argv and argv[0].endswith(".rtk"):
        argv = ["run", *argv]
    return parser.parse_args(argv)


def native(code: str, output: Path, level: str):
    cc = shlex.split(os.environ.get("CC") or "cc")
    if not cc:
        raise ValueError("CC için derleyici adı gerekli")
    flags = [
        "-std=c11",
        f"-O{level}",
        "-fstack-protector-strong",
        "-ffp-contract=off",
        "-x",
        "c",
        "-",
        "-o",
        str(output),
    ]
    if code.startswith(MARKER):
        flags.extend(f"-l:lib{library}" for library in LIBRARIES)
    if code.removeprefix(MARKER).startswith(SQLITE):
        flags.append("-l:libsqlite3.so.0")
    result = subprocess.run([*cc, *flags], check=False, input=code.encode("utf-8"))
    if result.returncode:
        hint = " (masaüstü için GTK 3 ve Cairo gerekli)" if code.startswith(MARKER) else ""
        raise ValueError(f"{cc[0]} derlemesi başarısız{hint}")


def execute(opts: argparse.Namespace) -> int:
    if opts.command == "init":
        return projects.init(opts.root)
    if opts.command == "test":
        return projects.tests(opts.root, native)
    if opts.command == "game":
        return game.execute(opts)
    path = opts.source
    if opts.command == "web":
        return web.execute(opts, native)
    if opts.command == "check" and path.suffix in web.COMPILERS:
        web.asset(path)
        print(f"{path} OK")
        return 0
    if path.suffix != ".rtk":
        raise ValueError("kaynak uzantısı .rtk olmalı")
    source = path.read_text(encoding="utf-8")
    try:
        code = compile_source(source, str(path), optimize=getattr(opts, "O", "2") in ("2", "3"))
    except CompileError as error:
        print(error.display(str(path), source), file=sys.stderr)
        return 1
    if code.startswith(game.MARKER) and opts.command in ("run", "build"):
        if getattr(opts, "output", None):
            raise ValueError("oyun kitaplığı proje içindeki .retak dizinine yazılır")
        return game.project(path, code, opts.command == "run")
    if opts.command == "check":
        print(f"{path} OK")
    elif opts.command == "run":
        with tempfile.TemporaryDirectory(prefix="retak-") as tmp:
            exe = Path(tmp) / "program"
            native(code, exe, opts.O)
            status = subprocess.run([str(exe), *opts.args], check=False).returncode
            return status if status >= 0 else 128 - status
    elif opts.command == "emit-c" and opts.output is None:
        sys.stdout.write(code)
    else:
        output = opts.output or Path("build") / path.stem
        if output.resolve() == path.resolve() or output.suffix == ".rtk":
            raise ValueError("çıktı kaynak dosyasının üzerine yazılamaz")
        output.parent.mkdir(parents=True, exist_ok=True)
        # Publish only a complete build. Leave an existing binary intact on errors.
        with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
            artifact = Path(tmp) / "output"
            if opts.command == "emit-c":
                artifact.write_text(code, encoding="utf-8")
            else:
                native(code, artifact, opts.O)
            artifact.replace(output)
        print(output)
    return 0


def main() -> int:
    try:
        return execute(options(sys.argv[1:]))
    except CompileError as error:
        print(error.display("<retak>", ""), file=sys.stderr)
        return 1
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        print(f"retak: {error}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        return 130
