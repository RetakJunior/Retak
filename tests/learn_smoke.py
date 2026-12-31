"""Check the published course UI and run the exact snippets a reader copies."""

import subprocess
import sys
import tempfile
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
CLI = [sys.executable, ROOT / "retak"]


def verify_example(lesson):
    with tempfile.TemporaryDirectory() as path:
        for block in lesson.locator(".code").all():
            name = block.locator(".codebar span").text_content()
            if name in {"dene.rtk", "hesap.rtk"}:
                (Path(path) / name).write_text(block.locator("code").text_content(), encoding="utf-8")
        expected = lesson.locator(".result").text_content()
        if lesson.get_attribute("id") == "ders-12":
            with subprocess.Popen(
                [*CLI, "web", "dev", "dene.rtk"], cwd=path, stdout=subprocess.PIPE, text=True
            ) as server:
                try:
                    page = lesson.page.context.new_page()
                    page.goto(server.stdout.readline().strip() + "?ad=Ada")
                    expect(page.locator("h1")).to_have_text(expected)
                    page.close()
                finally:
                    server.terminate()
                    server.wait(timeout=10)
        else:
            output = subprocess.check_output([*CLI, "dene.rtk"], cwd=path, text=True, timeout=15)
            assert output == expected + "\n", (expected, output)


def main():
    with sync_playwright() as driver:
        browser = driver.chromium.launch()
        page = browser.new_context().new_page()
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto((ROOT / "build/learn/index.html").as_uri())
        cards = page.locator(".card")
        expect(cards).to_have_count(12)
        page.locator("#tema").click()
        page.locator("#start").click()
        page.set_viewport_size({"width": 360, "height": 800})
        for index in range(12):
            lesson = page.locator("article:target")
            expect(lesson).to_have_id(f"ders-{index+1:02}")
            assert page.evaluate("document.documentElement.scrollWidth === innerWidth")
            verify_example(lesson)
            lesson.locator(".quiz button:not([data-correct])").first.click()
            expect(lesson.locator(".retry")).to_be_visible()
            expect(page.locator("#score")).to_have_text(str(index))
            lesson.locator("[data-correct]").click()
            expect(lesson.locator(".success")).to_be_visible()
            expect(page.locator("#score")).to_have_text(str(index+1))
            if index == 0:
                page.reload()
                expect(page.locator("html")).to_have_attribute("data-theme", "gece")
                page.locator(".back").click()
                expect(page.locator("#score")).to_have_text("1")
                page.locator("#start").click()
            else:
                page.locator("#next").click()
        expect(page.locator(".card.done")).to_have_count(12)
        page.locator('[href="#kurulum"]').first.click()
        expect(page.locator("#kurulum")).to_be_visible()
        page.locator("#menu").click()
        page.locator('nav [href="#ornekler"]').click()
        expect(page.locator("#ornekler")).to_be_in_viewport()
        assert not errors, errors
        browser.close()
        print("12 Retak lessons, quiz feedback, navigation, theme and saved progress OK")


if __name__ == "__main__":
    main()
