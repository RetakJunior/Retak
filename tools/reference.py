"""Publish the forAI Markdown, a static reader and offline installation files."""

import re
import shutil
from html import escape
from string import Template

from package import OUT, ROOT, VERSION

SOURCE = ROOT / "learn/forAI"
SITE = ROOT / "build/learn"
BASE = "https://retakjunior.github.io/Retak/"


def render(markdown):
    """The guide uses headings, single-line paragraphs, inline code and fences."""
    body, links = [], []
    fence = None
    for line in markdown.splitlines():
        if line.startswith("```"):
            if fence is None:
                fence = line[3:]
                body.append(f'<pre><code class="language-{escape(fence)}">')
            else:
                body.append("</code></pre>\n")
                fence = None
        elif fence is not None:
            body.append(escape(line) + "\n")
        elif line.startswith("## "):
            title = line[3:]
            anchor = re.sub("[^a-z0-9]+", "-", title.lower()).strip("-")
            links.append(f'<li><a href="#{anchor}">{escape(title)}</a></li>')
            body.append(f'<h2 id="{anchor}">{escape(title)}</h2>\n')
        elif line.startswith("# "):
            body.append(f"<h1>{escape(line[2:])}</h1>\n")
        elif line:
            content = re.sub(r"`([^`]+)`", r"<code>\1</code>", escape(line))
            body.append(f"<p>{content}</p>\n")
    if fence is not None:
        raise ValueError("Unclosed Markdown fence")
    reader = Template((SOURCE / "reader.html").read_text(encoding="utf-8"))
    return reader.substitute(body="".join(body), links="".join(links), version=VERSION)


def build():
    target = SITE / "forAI"
    target.mkdir(parents=True, exist_ok=True)
    source = SOURCE / "README.md"
    page = render(source.read_text(encoding="utf-8"))
    (target / "index.html").write_text(page, encoding="utf-8")
    shutil.copyfile(source, target / "README.md")
    shutil.copyfile(source, SITE / "llms-full.txt")
    shutil.copyfile(SOURCE / "reader.css", target / "reader.css")
    shutil.copyfile(ROOT / "vscode/icons/logo.png", target / "fox.png")
    (SITE / "llms.txt").write_text(
        f"# Retak {VERSION}\n\n> A statically typed language targeting native Linux programs.\n\n"
        f"## Reference\n\n- [Retak forAI]({BASE}forAI/README.md)\n"
        f"- [Full text]({BASE}llms-full.txt)\n"
        f"- [Academy and Playground]({BASE})\n"
        "- [Source and examples](https://github.com/RetakJunior/Retak)\n",
        encoding="utf-8",
    )
    for name in ("retak.vsix", f"Retak-{VERSION}-linux.zip"):
        shutil.copyfile(OUT / name, SITE / name)


if __name__ == "__main__":
    build()
