"""Generate a Godot library, sharing the normal Retak checker and ownership rules."""

import os
import shlex
import shutil
import subprocess
import tempfile
from importlib.resources import files
from pathlib import Path

from .model import CompileError, fail
from .stdlib import GAME, NODE, V2, V3

MARKER = "#define RK_GAME 1\n"
KINDS = {"bool": "bool", NODE: "node", V2: "vec2", V3: "vec3", "str": "str", "f64": "real"}
CALLBACKS = {"start": (), "physics": ("f64",), "contact": (NODE,)}


def resource(name):
    return files("retaklang").joinpath(name).read_text(encoding="utf-8")


def wrapper(types, name, result, *params):
    args = [f"{types[t]} p{i}" for i, t in enumerate(params)]
    signature = ", ".join([*args, "rk_site site"])
    lines = [f"static {types[result]} rk_game_{name}({signature}) {{"]
    lines.append("    rk_variant args[2], out;")
    for i, t in enumerate(params):
        lines.append(f"    rk_put_{KINDS[t]}(&args[{i}], p{i}, site);")
    lines.append(f'    rk_invoke("rtk_{name}", args, {len(params)}, &out, site);')
    if result != "void":
        lines.append(f"    {types[result]} value = rk_get_{KINDS[result]}(&out, site);")
    lines.append("    destroy(&out);")
    if result != "void":
        lines.append("    return value;")
    return "\n".join([*lines, "}"])


def generate(program, prototypes, lines, budget):
    if program.script or "main" in program.functions:
        node = program.script[0] if program.script else program.functions["main"].node
        fail(node, "oyun hedefinde main veya üst düzey komut yerine start kullanın")
    callbacks = []
    for name, params in CALLBACKS.items():
        fn = program.functions.get(name)
        if not fn:
            if name == "physics":
                raise CompileError("oyun için def physics(dt: float) gerekli")
            continue
        if fn.result != "void" or tuple(t for _, t in fn.params) != params:
            fail(fn.node, f"geçersiz oyun olayı: {name}({', '.join(params)}) -> None")
        callbacks.append(f"rk_{name} = {fn.symbol};")
    return MARKER + "\n".join(
        [
            resource("runtime.h"),
            resource("gdextension_interface.h"),
            resource("game.h"),
            *program.typedefs,
            *(wrapper(program.c_types, name, *sig) for name, sig in GAME.items()),
            *prototypes,
            *lines,
            "static void rk_bind(void) {",
            f"    rk_game_budget = {budget};",
            *callbacks,
            "}",
            "",
        ]
    )


def configure(commands):
    cli = commands.add_parser("game", help="Godot için Retak oyunu derle veya çalıştır")
    cli.add_argument("action", choices=["init", "build", "run", "edit", "export"])
    cli.add_argument("root", type=Path, nargs="?", default=Path("."))
    cli.add_argument("--target", choices=["linux", "windows"])
    cli.add_argument("--headless", action="store_true")
    cli.add_argument("--test", action="store_true", help="projeye --test ilet")


def execute(opts):
    from .compiler import compile_source

    if opts.action != "run" and (opts.headless or opts.test):
        raise ValueError("--headless ve --test yalnızca game run için geçerli")
    if opts.action == "init" and opts.target:
        raise ValueError("oyun şablonu platformdan bağımsızdır")
    if opts.action == "init":
        from .game_template import init

        return init(opts.root)
    path = opts.root / "main.rtk" if opts.root.is_dir() else opts.root
    if path.suffix != ".rtk":
        raise ValueError("kaynak uzantısı .rtk olmalı")
    code = compile_source(path.read_text(encoding="utf-8"), str(path))
    if not code.startswith(MARKER):
        raise ValueError("oyun için import retak.game as game gerekli")
    if opts.action == "edit" and opts.target:
        raise ValueError("editör kendi sisteminin kitaplığını kullanır")
    status = project(path, code, opts.action == "run", opts.target, opts.headless, opts.test)
    if opts.action == "edit":
        from .studio import edit

        return edit(path.resolve().parent)
    if opts.action == "export":
        from .game_export import export

        return export(path.resolve().parent, opts.target)
    return status


def project(path, code, run, target=None, headless=False, test=False):
    root = path.resolve().parent
    if not (root / "project.godot").is_file():
        raise ValueError("oyun kaynağının yanında project.godot gerekli")
    host = "windows" if os.name == "nt" else "linux"
    target = target or host
    if run and target != host:
        raise ValueError("farklı hedef için game build kullanın")
    default = (
        "cc"
        if target == host
        else ("x86_64-w64-mingw32-gcc" if target == "windows" else "x86_64-linux-gnu-gcc")
    )
    cc = os.getenv("RETAK_CC_" + target.upper()) or (os.getenv("CC") if target == host else None)
    flags = ["-std=c11", "-O2", "-shared", "-ffp-contract=off"]
    if target == "linux":
        flags += ["-fPIC", "-fvisibility=hidden", "-fstack-protector-strong", "-Wl,-z,defs"]
    output = root / ".retak"
    if output.is_symlink():
        raise ValueError(".retak dizini simgesel bağlantı olamaz")
    output.mkdir(exist_ok=True)
    lib = "game.dll" if target == "windows" else "game.so"
    with tempfile.TemporaryDirectory(dir=output) as tmp:
        tmp = Path(tmp)
        cmd = [*shlex.split(cc or default), *flags, "-x", "c", "-", "-o", str(tmp / lib)]
        subprocess.run(cmd, input=code.encode(), check=True)
        for name, src in (("host.gd", "game.gd"), ("game.gdextension", "game.gdextension")):
            (tmp / name).write_text(resource(src), encoding="utf-8")
            (tmp / name).replace(output / name)
        (tmp / lib).replace(output / lib)
    print(output / lib, flush=True)
    if not run:
        return 0
    cmd = [godot(), "--path", str(root)]
    if headless:
        cmd.append("--headless")
    if test:
        if headless:
            cmd += ["--fixed-fps", "60"]
        cmd += ["--", "--test"]
    return subprocess.run(cmd, check=False).returncode


def godot():
    godot = os.getenv("GODOT") or shutil.which("godot4") or shutil.which("godot")
    if not godot:
        raise ValueError(
            "Godot 4.4.1 gerekli. GODOT değişkenini çalıştırılabilir dosyaya ayarlayın"
        )
    return godot
