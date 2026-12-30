"""The packaged WSGI entry point. Deliberately independent of the Retak compiler."""

import contextlib
import os
import re
import subprocess
import sys
from http import HTTPStatus
from pathlib import Path
from urllib.parse import parse_qsl

ASSETS = {"/index.css": "text/css", "/index.js": "text/javascript"}
MAX_BODY = 32768
MAX_QUERY = 8192
CSP = (
    "default-src 'none'; style-src 'self'; script-src 'self'; img-src 'self' data:; "
    "connect-src 'self'; base-uri 'none'; form-action 'self'; frame-ancestors 'none'"
)


def response(start, code, body, mime="text/plain", head=False):
    headers = [
        ("Content-Type", mime + "; charset=utf-8"),
        ("Content-Length", str(len(body))),
        ("Cache-Control", "no-store"),
        ("X-Content-Type-Options", "nosniff"),
        ("Content-Security-Policy", CSP),
        ("Referrer-Policy", "same-origin"),
    ]
    if code == 303:
        headers.append(("Location", "/"))
    if code == 405:
        headers.append(("Allow", "GET, HEAD, POST"))
    start(f"{code} {HTTPStatus(code).phrase}", headers)
    return [b"" if head else body]


def fields(prefix, raw):
    if re.search(rb"%(?![0-9a-fA-F]{2})", raw):
        raise ValueError("invalid encoding")
    seen = set()
    result = bytearray()
    for key, value in parse_qsl(
        raw.decode("utf-8"), keep_blank_values=True, errors="strict", max_num_fields=64
    ):
        if not key or key in seen or "\0" in key or "\0" in value:
            raise ValueError("invalid field")
        seen.add(key)
        result.extend(prefix + key.encode() + b"\0" + value.encode() + b"\0")
    return result


def invoke(folder, database, method=None, path="/", data=b""):
    # Neither a URL nor a form field selects a file or an executable.
    env = {"RETAK_DATABASE": str(database) if method else ""}
    if method:
        env.update(RETAK_METHOD=method, RETAK_PATH=path)
    result = subprocess.run(
        [folder / "handler"],
        input=data,
        stdout=subprocess.PIPE,
        cwd=folder,
        timeout=5,
        check=True,
        env=env,
    )
    if not method:
        return 200, result.stdout
    status, sep, body = result.stdout.partition(b"\n")
    if not sep or status not in (b"200", b"201", b"303", b"400", b"403", b"404", b"405", b"422"):
        raise RuntimeError("Retak yanıtı eksik")
    return int(status), body


class Application:
    def __init__(self, folder, database):
        self.folder = folder.resolve()
        self.database = database.absolute()
        self.reload_script = b""

    def __call__(self, environ, start):
        method = environ["REQUEST_METHOD"]
        head = method == "HEAD"
        if method not in ("GET", "HEAD", "POST"):
            return response(start, 405, b"Method not allowed")
        try:
            path = environ.get("PATH_INFO", "/").encode("latin-1").decode()
            if "\0" in path or len(path) > 4096:
                raise ValueError("invalid path")
            if path in ASSETS:
                if method == "POST":
                    return response(start, 405, b"Method not allowed")
                payload = (self.folder / path[1:]).read_bytes()
                return response(start, 200, payload, ASSETS[path], head)
            query = environ.get("QUERY_STRING", "").encode("latin-1")
            if len(query) > MAX_QUERY:
                return response(start, 414, b"Query too long", head=head)
            data = fields(b"Q", query)
            if method == "POST":
                origin = environ["wsgi.url_scheme"] + "://" + environ.get("HTTP_HOST", "")
                if environ.get("HTTP_ORIGIN") != origin:
                    return response(start, 403, b"Origin mismatch")
                mime = environ.get("CONTENT_TYPE", "").split(";")[0].strip().lower()
                if mime != "application/x-www-form-urlencoded":
                    return response(start, 415, b"Unsupported media type")
                size = environ.get("CONTENT_LENGTH", "")
                if not re.fullmatch("[0-9]+", size):
                    return response(start, 411, b"Content-Length required")
                if len(size) > 8 or int(size) > MAX_BODY:
                    return response(start, 413, b"Body too large")
                raw = environ["wsgi.input"].read(int(size))
                if len(raw) != int(size):
                    raise ValueError("short body")
                data += fields(b"F", raw)
        except ValueError:
            return response(start, 400, b"Bad request", head=head)
        try:
            status, body = invoke(self.folder, self.database, "GET" if head else method, path, data)
        except subprocess.TimeoutExpired:
            return response(start, 504, b"Request timed out", head=head)
        except (OSError, RuntimeError, subprocess.CalledProcessError) as error:
            print(f"Retak: {error}", file=sys.stderr)
            return response(start, 500, b"Application error", head=head)
        if self.reload_script and status == 200:
            pos = body.lower().rfind(b"</body>")
            if pos >= 0:
                body = body[:pos] + self.reload_script + body[pos:]
            else:
                body += self.reload_script
        return response(start, status, body, "text/html", head)


def serve(app, port, launch=False):
    """Loopback test runner. Production servers import application directly."""
    import webbrowser
    from socketserver import ThreadingMixIn
    from wsgiref.simple_server import WSGIServer, make_server

    class LocalServer(ThreadingMixIn, WSGIServer):
        daemon_threads = True

        def get_request(self):
            sock, address = super().get_request()
            sock.settimeout(8)
            return sock, address

    def local(environ, start):
        host = environ.get("HTTP_HOST", "")
        if host not in (f"localhost:{actual}", f"127.0.0.1:{actual}"):
            return response(start, 403, b"Invalid host")
        return app(environ, start)

    with make_server("127.0.0.1", port, local, server_class=LocalServer) as server:
        actual = server.server_port
        url = f"http://localhost:{actual}/"
        print(url, flush=True)
        if launch and not webbrowser.open(url):
            print("Tarayıcı açılamadı. Yukarıdaki adresi açın.", file=sys.stderr)
        server.serve_forever()


BASE = Path(__file__).resolve().parent
application = Application(BASE, Path(os.environ.get("RETAK_DATABASE", BASE / "data.sqlite3")))

if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Retak yerel sunucu testi")
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()
    with contextlib.suppress(KeyboardInterrupt):
        serve(application, args.port)
