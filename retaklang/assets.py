"""Compile Retak themes and browser events without executing project code."""

import ast
import json
import re

from .model import CompileError, fail
from .parser import Parser

# CSS strings, escapes and comments are opaque. Theme references in quoted
# content must remain literal, and braces inside it cannot delimit a rule.
CSS_TOKEN = re.compile(
    r"""(?P<opaque>/\*.*?\*/|"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'|\\.)"""
    r"""|(?P<bad>/\*|["'])|(?P<theme>@theme\s+(?P<name>[a-zA-Z][\w-]*)\s*\{)"""
    r"""|(?P<var>\$[a-zA-Z_][\w-]*)|(?P<brace>[{}])""",
    re.S,
)


def stylesheet(source, filename):
    def error(offset, message):
        line = source.count("\n", 0, offset) + 1
        col = len(source[source.rfind("\n", 0, offset) + 1 : offset].encode())
        raise CompileError(message, line, col, (filename, source))

    out, stack, themes, references = [], [], {}, {}
    theme = None
    last = 0
    for match in CSS_TOKEN.finditer(source):
        pos = match.start()
        out.append(source[last:pos])
        last = match.end()
        value = match.group()
        if match["bad"]:
            error(pos, "kapanmayan stil metni veya yorum")
        if match["theme"]:
            if stack:
                error(pos, "@theme dosyanın üst düzeyinde olmalı")
            theme = match["name"]
            if theme in themes:
                error(pos, "yinelenen tema")
            themes[theme] = set()
            stack.append(pos)
            selector = ":root" if theme == "default" else f':root[data-theme="{theme}"]'
            value = selector + " {"
        elif match["var"]:
            name = value[1:]
            if theme and re.compile(r"\s*:").match(source, last):
                if name in themes[theme]:
                    error(pos, f"yinelenen tema değişkeni {value}")
                themes[theme].add(name)
                value = "--" + name
            else:
                references.setdefault(name, pos)
                value = f"var(--{name})"
        elif match["brace"]:
            if value == "{":
                if theme:
                    error(pos, "tema içinde iç içe kural kullanılamaz")
                stack.append(pos)
            elif stack:
                stack.pop()
                theme = None
            else:
                error(pos, "fazladan '}'")
        out.append(value)
    if stack:
        error(stack[-1], "'}' eksik")
    for name, pos in references.items():
        if name not in themes.get("default", set()):
            error(pos, f"@theme default içinde ${name} tanımlanmadı")
    return "".join(out) + source[last:]


def quoted(node):
    if not isinstance(node, ast.Constant) or not isinstance(node.value, str):
        fail(node, "metin sabiti bekleniyor")
    return json.dumps(node.value, ensure_ascii=True)


def element(node):
    return f"document.getElementById({quoted(node)})"


def call(node):
    if not isinstance(node, ast.Call) or not isinstance(node.func, ast.Name) or node.keywords:
        fail(node, "tarayıcı işlevi bekleniyor")
    return node.func.id, node.args


def expression(node):
    if isinstance(node, ast.Constant):
        return quoted(node)
    if isinstance(node, ast.Compare) and len(node.ops) == 1:
        op = {ast.Eq: "===", ast.NotEq: "!=="}.get(type(node.ops[0]))
        if op:
            return f"({expression(node.left)} {op} {expression(node.comparators[0])})"
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.Not):
        return f"!({expression(node.operand)})"
    name, args = call(node)
    if name == "theme" and not args:
        return '(document.documentElement.dataset.theme || "default")'
    if name == "value" and len(args) == 1:
        return element(args[0]) + ".value"
    if name == "has" and len(args) == 2:
        return f"{element(args[0])}.classList.contains({quoted(args[1])})"
    fail(node, "bilinmeyen tarayıcı ifadesi veya yanlış argüman sayısı")


def action(node):
    name, args = call(node)
    if name == "set_theme" and len(args) == 1:
        return "document.documentElement.dataset.theme = " + quoted(args[0])
    if name == "prevent" and not args:
        return "event.preventDefault()"
    if name == "focus" and len(args) == 1:
        return element(args[0]) + ".focus()"
    if name == "text" and len(args) == 2:
        return f"{element(args[0])}.textContent = {expression(args[1])}"
    if name in ("add", "remove", "toggle") and len(args) == 2:
        return f"{element(args[0])}.classList.{name}({quoted(args[1])})"
    fail(node, f"geçersiz tarayıcı komutu veya argüman sayısı '{name}'")


def actions(body):
    for stmt in body:
        if isinstance(stmt, ast.If):
            yield f"if ({expression(stmt.test)}) {{"
            yield from actions(stmt.body)
            if stmt.orelse:
                yield "} else {"
                yield from actions(stmt.orelse)
            yield "}"
        elif isinstance(stmt, ast.Expr):
            yield action(stmt.value) + ";"
        else:
            fail(stmt, "tarayıcı olayında komut veya if bekleniyor")


class BrowserParser(Parser):
    def generate(self):
        yield '"use strict";'
        while self.current:
            tokens = self.take()
            if tokens[0].string != "on" or not self.at("{"):
                self.error(tokens[0], 'on("kimlik", "click") { ... } bekleniyor')
            node = self.fragment(tokens, expression=True)
            name, args = call(node)
            if name != "on" or len(args) != 2:
                fail(node, "on için kimlik ve olay adı gerekli")
            event = quoted(args[1])
            if args[1].value not in ("click", "input", "change", "submit", "keydown"):
                fail(args[1], "desteklenmeyen tarayıcı olayı")
            yield f"{element(args[0])}?.addEventListener({event}, event => {{"
            yield from actions(self.block(tokens))
            yield "});"


def javascript(source, filename):
    try:
        return "\n".join(BrowserParser(source, filename).generate()) + "\n"
    except RecursionError:
        raise CompileError("tarayıcı ifadesi fazla iç içe", origin=(filename, source)) from None
