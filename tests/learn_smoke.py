"""Run published examples, exercises, progression and the local WASM worker."""

import os
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
CLI = [sys.executable, ROOT / "retak"]
SITE = ROOT / "build/learn"


def verify_example(item):
    for source, expected in zip(item["sources"], item["results"], strict=True):
        with tempfile.TemporaryDirectory() as path:
            folder = Path(path)
            (folder / "dene.rtk").write_text(source)
            if item["module"]:
                (folder / "hesap.rtk").write_text(item["module"])
            if item["desktop"]:
                subprocess.run(
                    [*CLI, "build", "dene.rtk", "-o", "demo"],
                    cwd=path,
                    check=True,
                    stdout=subprocess.DEVNULL,
                )
                if os.environ.get("RETAK_TEST_XVFB"):
                    with subprocess.Popen(["./demo"], cwd=path) as app:
                        try:
                            time.sleep(0.45)
                            assert app.poll() is None, item
                        finally:
                            app.terminate()
                continue
            if item["web"]:
                subprocess.run(
                    [*CLI, "web", "build", "dene.rtk"],
                    cwd=path,
                    check=True,
                    stdout=subprocess.DEVNULL,
                )
                result = (folder / "build/site/index.html").read_text()
            else:
                result = subprocess.check_output(
                    [*CLI, "dene.rtk"], cwd=path, text=True, timeout=10
                )
            assert result.strip() == expected.strip(), (item["title"], expected, result)


def verify_flow(page, url):
    page.goto(url)
    expect(page.locator(".card")).to_have_count(90)
    page.evaluate('localStorage.setItem("retak.learn.#ders-02","1")')
    page.goto(url + "#konu-50")
    expect(page.locator("article:target")).to_have_id("konu-01")
    page.reload()
    expect(page.locator("#score")).to_have_text("1")
    for i in range(90):
        page.goto(url + f"#konu-{i + 1:02}")
        expect(page.locator("article:target")).to_have_id(f"konu-{i + 1:02}")
        expect(page.locator("article:target fieldset")).to_have_count(5)
        assert page.evaluate("document.documentElement.scrollWidth === innerWidth"), i
        for correct in [3, 4] if i == 0 else [5]:
            page.evaluate(
                """count=>{
              const quiz = document.querySelector('article:target .quiz');
              [...quiz.querySelectorAll("fieldset")].forEach((row,n)=>{
                if(new Set([...row.querySelectorAll("label")].map(x=>x.textContent)).size!==3)
                    throw Error("duplicate option: "+row.textContent);
                row.querySelector(n<count?'input[value="0"]':'input[value="1"]').click();
              });
              quiz.querySelector("button").click();
            }""",
                correct,
            )
            if correct == 3:
                expect(page.locator("#next")).to_be_hidden()
                page.locator("article:target .quiz button").click()
            else:
                expect(page.locator("#next")).to_be_visible()
    page.reload()
    expect(page.locator("#score")).to_have_text("90")
    page.locator("#next").click()
    expect(page.locator(".card").last).to_be_in_viewport()
    page.locator("#tema").click()
    page.reload()
    expect(page.locator("html")).to_have_attribute("data-theme", "gece")


def verify_browser_examples(page):
    """Compare both snippets of every non-GTK lesson using one WASM runtime."""
    page.add_script_tag(url="pyodide.js")
    r = page.evaluate("""async ()=>{
      const py=await loadPyodide({indexURL:new URL('.',location.href).href});
      await py.loadPackage("sqlite3");
      py.unpackArchive(await (await fetch("compiler.zip")).arrayBuffer(),"zip");
      py.runPython("from interpreter import run");
      const run=py.globals.get("run");
      const failures=[];
      let count=0;
      for (const p of document.querySelectorAll('article[id^="konu-"]')) {
        if(p.querySelector(".local"))continue;
        const blocks=Array.from(p.querySelectorAll(".code code"),c=>c.textContent);
        const targets=Array.from(p.querySelectorAll(".result"),c=>c.textContent.trim());
        for (const [i,code] of [blocks.at(-3),blocks.at(-1)].entries()){
          const files={"dene.rtk":code};
          if (blocks.length===4) files["hesap.rtk"]=blocks[0];
          const result=JSON.parse(run(JSON.stringify({entry:"dene.rtk",files})));
          if(result.error|| result.output.trim()!==targets[i]) failures.push([p.id,result]);
          count++;
        }
      }
      return {count,failures};
    }""")
    assert r["count"] == 156 and not r["failures"], r


def verify_worker(page, url):
    page.goto(url + "#editor")
    expect(page.locator("#source")).to_be_visible()

    def run(code, expected):
        page.fill("#source", code)
        page.click("#run-code")
        expect(page.locator("#console")).to_contain_text(expected, timeout=60000)

    run("n: u8 = 255\nn++", "u8 taşması")
    run('s = "🦊 " + str(42)\ns += str(True)\nprint(s)', "🦊 42True")
    run('s = "x"\nwhile (True) { s += s }', "bellek sınırı")
    run("for (i = 1, i++, i =< 3) { print(i) }", "1 2 3")
    run('import retak.sqlite as db\nprint(db.query("SELECT 42", [])[0])', "42")
    run('import retak.web as web\nweb.open {\n?ad = "Ada"\n<h1>?ad</h1>\n}', "<h1>Ada</h1>")
    page.fill("#source", "while (True) { pass }")
    page.click("#run-code")
    expect(page.locator("#console")).to_have_text("Çalışıyor…", timeout=60000)
    page.click("#stop-code")
    expect(page.locator("#console")).to_have_text("Durduruldu.")
    run('print("Yeniden")', "Yeniden")
    page.reload()
    expect(page.locator("#source")).to_have_value('print("Yeniden")')


def main():
    with (
        ThreadingHTTPServer(
            ("127.0.0.1", 0), partial(SimpleHTTPRequestHandler, directory=SITE)
        ) as server,
        sync_playwright() as pw,
    ):
        Thread(target=server.serve_forever, daemon=True).start()
        url = f"http://127.0.0.1:{server.server_port}/"
        browser = pw.chromium.launch()
        page = browser.new_page(viewport={"width": 360, "height": 780}, reduced_motion="reduce")
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(url)
        page.click("#menu")
        page.click('nav a[href="forAI/index.html"]')
        expect(page.locator("h1")).to_have_text("Retak forAI")
        headings = [
            line[3:] for line in (ROOT / "learn/forAI/README.md").read_text().splitlines()
            if line.startswith("## ")
        ]
        expect(page.locator("main h2")).to_have_count(len(headings))
        expect(page.get_by_role("heading", name="Native games in Retak 0.7")).to_be_visible()
        assert page.evaluate("document.documentElement.scrollWidth === innerWidth")
        markdown = (ROOT / "learn/forAI/README.md").read_bytes()
        for name in ("forAI/README.md", "llms-full.txt"):
            assert page.request.get(url + name).body() == markdown
        assert page.request.get(url + "retak.vsix").body() == (ROOT / "dist/retak.vsix").read_bytes()
        page.goto(url)
        examples = page.locator('article[id^="konu-"]').evaluate_all("""pages=>pages.map(p=>{
            const blocks=[...p.querySelectorAll('.code code')].map(el=>el.textContent);
            return {title:p.id, sources:[blocks.at(-3),blocks.at(-1)],
              results:[p.querySelector('.result').textContent,p.querySelector('details .result')?.textContent],
              module:blocks.length===4?blocks[0]:null,desktop:!!p.querySelector('.local'),
              web:blocks.at(-2).includes('web dev')};
        })""")
        assert len(examples) == 90
        with ThreadPoolExecutor(max_workers=3) as pool:
            results = pool.map(verify_example, examples)
            verify_flow(page, url)
            verify_worker(page, url)
            verify_browser_examples(page)
            list(results)
        assert not errors, errors
        browser.close()
        server.shutdown()
        print("90 lessons, solutions, quiz progression, migration and WASM OK")


if __name__ == "__main__":
    main()
