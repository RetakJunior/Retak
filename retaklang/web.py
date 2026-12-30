"""Build static HTML, package WSGI, or preview a Retak site with live reload."""

import tempfile
import threading
from importlib.resources import files
from pathlib import Path

from .assets import javascript, stylesheet
from .compiler import compile_source
from .model import CompileError
from .stdlib import SQLITE, WEB
from .wsgi import Application, invoke, response, serve

COMPILERS = {".rtks": stylesheet, ".rtkjs": javascript}
RELOAD = """
(() => {
  const revision = REVISION;
  setInterval(async () => {
    try {
      const r = await fetch('/_retak/revision', {cache: 'no-store'});
      if (r.ok && Number(await r.text()) !== revision) location.reload();
    } catch {}
  }, 750);
})();
"""


def configure(commands):
    web = commands.add_parser("web", help="statik site, yerel önizleme veya WSGI paketi")
    modes = web.add_subparsers(dest="mode", required=True)
    for name in ("build", "pack", "dev", "serve"):
        cmd = modes.add_parser(name)
        cmd.add_argument("source", type=Path, metavar="DOSYA.rtk")
        if name in ("build", "pack"):
            cmd.add_argument("-o", "--output", type=Path)
        else:
            cmd.add_argument("--port", type=int, default=0)
            cmd.add_argument("--db", type=Path)
            cmd.add_argument("--open", action="store_true")


def asset(path):
    return COMPILERS[path.suffix](path.read_text(encoding="utf-8"), str(path))


def compile_site(source, folder, native):
    result = compile_source(source.read_text(encoding="utf-8"), str(source))
    if not result.removeprefix(SQLITE).startswith(WEB):
        raise ValueError("web projesi için retak.web çağrısı gerekli")
    for ext, target in ((".rtks", "index.css"), (".rtkjs", "index.js")):
        path = source.with_suffix(ext)
        content = asset(path) if path.exists() else ""
        (folder / target).write_text(content, encoding="utf-8")
    native(result, folder / "handler", "3")


def publish(source, output, mode, native):
    names = ["index.css", "index.js"]
    output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output) as temp:
        stage = Path(temp).resolve()
        compile_site(source, stage, native)
        if mode == "build":
            _, html = invoke(stage, None)
            (stage / "index.html").write_bytes(html)
            names.append("index.html")
        else:
            (stage / "app.py").write_bytes(files("retaklang").joinpath("wsgi.py").read_bytes())
            names.extend(["handler", "app.py"])
        for name in names:
            if (output / name).is_dir():
                raise ValueError(f"çıktı yolu bir klasör: {output / name}")
        for name in names:
            (stage / name).replace(output / name)
    print(output / names[-1])


def snapshot(source):
    paths = [source.with_suffix(suffix) for suffix in COMPILERS]
    paths.extend(source.parent.rglob("*.rtk"))
    return sorted((str(p), p.stat().st_mtime_ns, p.stat().st_size) for p in paths if p.is_file())


class Preview:
    def __init__(self, source, folder, db, native):
        self.source = source
        self.folder = folder
        self.native = native
        self.app = Application(folder, db)
        self.lock = threading.Lock()
        self.revision = 0
        self.last = None
        self.refresh()

    def refresh(self):
        current = snapshot(self.source)
        if current == self.last:
            return
        with tempfile.TemporaryDirectory(dir=self.folder) as temp:
            stage = Path(temp)
            compile_site(self.source, stage, self.native)
            for name in ("index.css", "index.js", "handler"):
                (stage / name).replace(self.folder / name)
        self.last = current
        self.revision += 1
        self.app.reload_script = (
            f'<script defer src="/_retak/reload.js?v={self.revision}"></script>'.encode()
        )

    def __call__(self, environ, start):
        with self.lock:
            try:
                self.refresh()
            except (CompileError, ValueError, OSError) as error:
                message = (
                    error.display(str(self.source), "")
                    if isinstance(error, CompileError)
                    else str(error)
                )
                print(message, flush=True)
                return response(start, 503, message.encode())
            if environ["PATH_INFO"] == "/_retak/reload.js":
                js = RELOAD.replace("REVISION", str(self.revision))
                return response(start, 200, js.encode(), "text/javascript")
            if environ["PATH_INFO"] == "/_retak/revision":
                return response(start, 200, str(self.revision).encode())
        return self.app(environ, start)


def execute(opts, native):
    source = opts.source.resolve()
    if source.suffix != ".rtk":
        raise ValueError("web giriş dosyasının uzantısı .rtk olmalı")
    if opts.mode in ("build", "pack"):
        default = "site" if opts.mode == "build" else "server"
        publish(source, opts.output or Path("build") / default, opts.mode, native)
        return 0
    if not 0 <= opts.port <= 65535:
        raise ValueError("port 0..65535 olmalı")
    database = opts.db or source.with_suffix(".sqlite3")
    with tempfile.TemporaryDirectory(prefix="retak-web-") as temp:
        folder = Path(temp)
        if opts.mode == "dev":
            app = Preview(source, folder, database, native)
        else:
            compile_site(source, folder, native)
            app = Application(folder, database)
        serve(app, opts.port, opts.open)
    return 0
