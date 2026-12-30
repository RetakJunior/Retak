"""Exercise the same site via file:, live preview and a separate Gunicorn worker."""

import shutil
import socket
import subprocess
import sys
import tempfile
from contextlib import contextmanager
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
CLI = [sys.executable, ROOT / "retak", "web"]


@contextmanager
def running(command, **kwargs):
    with subprocess.Popen(command, stdout=subprocess.PIPE, text=True, **kwargs) as child:
        try:
            yield child
        finally:
            child.terminate()
            child.wait(timeout=10)


def verify(browser, url, mode):
    page = browser.new_page(viewport={"width": 1280, "height": 900})
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto(url)
    expect(page.locator("body")).to_have_css("background-color", "rgb(16, 19, 31)")
    sample = page.evaluate("""async () => {
        const button = document.querySelector('#theme');
        await new Promise(requestAnimationFrame);
        const start = performance.now();
        button.click();
        const color = getComputedStyle(document.body).backgroundColor;
        const styled = performance.now();
        await new Promise(requestAnimationFrame);
        return [color, styled - start, performance.now() - start];
    }""")
    print(mode, "style ms, next frame ms", sample[1:])
    assert sample[0] == "rgb(248, 246, 241)"
    page.get_by_role("button", name="Koyu tema").click()
    expect(page.locator("body")).to_have_css("background-color", "rgb(16, 19, 31)")
    note = "İzmir'de <Ay> & Jüpiter 🌙"
    page.locator("#note").fill(note)
    if mode == "file":
        page.locator("#preview").click()
        expect(page.locator("#draft")).to_have_text(note)
    else:
        page.get_by_role("button", name="Gözlemi kaydet").click()
        expect(page.locator("li").first).to_have_text(note)
        page.reload()
        expect(page.locator("li")).to_have_count(1)
        expect(page.locator("li")).to_have_text(note)
    page.set_viewport_size({"width": 360, "height": 800})
    assert page.evaluate("document.documentElement.scrollWidth === innerWidth")
    assert not errors, errors
    return page


def main():
    with tempfile.TemporaryDirectory(prefix="Retak Web ") as tmp, sync_playwright() as driver:
        root = Path(tmp)
        project = root / "kaynak"
        shutil.copytree(ROOT / "examples/web", project, ignore=shutil.ignore_patterns("*.sqlite3*"))
        source = project / "index.rtk"
        site = root / "site"
        server = root / "server"
        browser = driver.chromium.launch()
        subprocess.run([*CLI, "build", source, "-o", site], check=True)
        verify(browser, (site / "index.html").as_uri(), "file").close()
        with running([*CLI, "dev", source]) as dev:
            page = verify(browser, dev.stdout.readline().strip(), "localhost")
            style = project / "index.rtks"
            style.write_text(style.read_text().replace("#10131f", "#112233"))
            expect(page.locator("body")).to_have_css("background-color", "rgb(17, 34, 51)")
            page.close()
            style.write_text(style.read_text().replace("#112233", "#10131f"))
        subprocess.run([*CLI, "pack", source, "-o", server], check=True)
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            sock.listen()
            fd = sock.fileno()
            command = [sys.executable, "-m", "gunicorn", "-b", f"fd://{fd}", "app:application"]
            with running(command, cwd=server, pass_fds=(fd,)):
                verify(browser, f"http://127.0.0.1:{sock.getsockname()[1]}/", "wsgi").close()
        browser.close()


if __name__ == "__main__":
    main()
