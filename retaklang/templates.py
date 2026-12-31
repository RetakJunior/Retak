"""Line-preserving lowering for web.open blocks before Retak tokenization."""

import io
import re
import tokenize

from .model import CompileError

OPEN = re.compile(r"^(\s*)web\.open\s*\{\s*(?:#.*)?$")
CONTROL = re.compile(r"(?:if|for|while)\s*\(.*\)\s*\{|(?:}\s*)?else(?:\s+if\s*\(.*\))?\s*\{")
NAME = re.compile(r"\?([^\W\d]\w*(?:\.[^\W\d]\w*)*)")
ASSIGN = re.compile(r"\?[^\W\d]\w*\s*=(?!=)")
TAG = re.compile(r"</?([A-Za-z][\w:-]*)|<!")


class Text:
    """Never treat tag attributes, comments, script or style as HTML text."""

    def __init__(self):
        self.tag = self.quote = self.raw = ""
        self.comment = False

    def render(self, line, error):
        parts = []
        i = start = 0
        while i < len(line):
            if self.comment:
                end = line.find("-->", i)
                if end < 0:
                    break
                self.comment = False
                i = end + 3
                continue
            if self.raw:
                match = re.search(r"</" + self.raw + r"(?=[\s/>])", line[i:], re.I)
                if not match:
                    break
                i += match.start()
                self.raw = ""
            c = line[i]
            if self.tag:
                if c == "?" and NAME.match(line, i) and not re.match(r"\?[-\w.]+=", line[i:]):
                    error("etiket içinde ?değer kullanılamaz, metin alanına taşıyın", i)
                if self.quote:
                    if c == self.quote:
                        self.quote = ""
                elif c in "'\"":
                    self.quote = c
                elif c == ">":
                    if self.tag in ("script", "style"):
                        self.raw = self.tag
                    self.tag = ""
            elif line.startswith("<!--", i):
                self.comment = True
                i += 4
                continue
            elif match := TAG.match(line, i):
                self.tag = match.group().lower()[1:]
                i = match.end()
                continue
            elif line.startswith("??", i):
                parts.append(f"web.html({line[start : i + 1]!r})")
                i = start = i + 2
                continue
            elif match := NAME.match(line, i):
                if i > start:
                    parts.append(f"web.html({line[start:i]!r})")
                parts.append(f"web.show({match[1]})")
                i = start = match.end()
                continue
            i += 1
        parts.append(f"web.html({(line[start:] + chr(10))!r})")
        return "; ".join(parts)


def expand(source, filename):
    if "web.open" not in source:
        return source
    lines = source.split("\n")
    state = None
    stack = []
    for index, line in enumerate(lines):

        def error(message, col=0, row=index, raw=line):
            raise CompileError(message, row + 1, len(raw[:col].encode()), (filename, source))

        if state is None:
            if not OPEN.fullmatch(line):
                continue
            # web.open inside a triple quoted literal is data.
            tokens = tokenize.generate_tokens(io.StringIO("\n".join(lines[: index + 1])).readline)
            try:
                if not any(t.start[0] == index + 1 and t.string == "web" for t in tokens):
                    continue
            except (tokenize.TokenError, SyntaxError):
                continue
            state = Text()
            stack.append(index)
            lines[index] = ""
            continue
        text = line.strip()
        if not (state.tag or state.raw or state.comment):
            if text == "}":
                stack.pop()
                if not stack:
                    state = None
                    lines[index] = ""
                continue
            if CONTROL.fullmatch(text):
                if not text.startswith("}") and not text.startswith("else"):
                    stack.append(index)
                continue
            if ASSIGN.match(text):
                lines[index] = text[1:]
                continue
        lines[index] = state.render(line, error)
    if stack:
        raise CompileError("web.open bloğunda '}' eksik", stack[-1] + 1, 0, (filename, source))
    return "\n".join(lines)
