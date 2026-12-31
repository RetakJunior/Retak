"""Parse Retak blocks and loop headers, reusing Python's expression AST."""

import ast
import io
import tokenize
from bisect import bisect_right

from .model import CompileError, fail
from .templates import expand

HEADERS = {
    "if": "if (i = 10) { ... }",
    "while": "while (i < 10) { ... }",
    "for": "for (i = 10, i++, i =< 100) { ... }",
    "def": "def f(n: int) -> int { ... }",
    "class": "class Nokta { x: int }",
    "else": "else { ... }",
    "elif": "else if (i = 10) { ... }",
}


class CountedFor(ast.stmt):
    _fields = ("initial", "step", "test", "body")

    def __init__(self, initial, step, test, body):
        self.initial = initial
        self.step = step
        self.test = test
        self.body = body


class Parser:
    def __init__(self, source, filename):
        self.origin = filename, source
        self.lines = source.split("\n")
        self.chunks = iter(self.scan(source))
        self.current = next(self.chunks, [])

    def error(self, token, message):
        line, col = token.start
        raise CompileError(message, line, len(self.lines[line - 1][:col].encode()), self.origin)

    def scan(self, source):
        """Split only at block boundaries and separators outside () and []."""
        group = []
        stack = []
        pairs = {"(": ")", "[": "]", "{": "}"}
        try:
            for token in tokenize.generate_tokens(io.StringIO(source).readline):
                if token.type in (tokenize.COMMENT, tokenize.INDENT, tokenize.DEDENT):
                    continue
                text = token.string
                if text in ("}", ")", "]"):
                    if not stack or pairs[stack[-1].string] != text:
                        self.error(token, f"eşleşmeyen '{text}'")
                    stack.pop()
                inside = bool(stack) and stack[-1].string != "{"
                if text in ("{", "}") and inside:
                    self.error(token, "ifade içinde blok kullanılamaz")
                if text in pairs:
                    stack.append(token)
                if token.type in (tokenize.NL, tokenize.NEWLINE, tokenize.ENDMARKER):
                    if inside:
                        continue
                elif text not in ("{", "}", ";") or inside:
                    group.append(token)
                    continue
                if group:
                    yield group
                    group = []
                if text in ("{", "}"):
                    yield [token]
        except (tokenize.TokenError, SyntaxError) as exc:
            if not stack:
                line = exc.args[1][0] if isinstance(exc, tokenize.TokenError) else exc.lineno
                raise CompileError(exc.args[0], line or 1, 0, self.origin) from None
        if stack:
            self.error(stack[-1], f"'{pairs[stack[-1].string]}' eksik")

    def take(self):
        tokens = self.current
        self.current = next(self.chunks, [])
        return tokens

    def at(self, text):
        return self.current and self.current[0].string == text

    def locate(self, node, token):
        line, col = token.start
        node.lineno = line
        node.col_offset = len(self.lines[line - 1][:col].encode())
        node.origin = self.origin
        return node

    def fragment(self, tokens, *, expression=False, condition=False, suffix=""):
        """Parse one statement or expression. Keep original UTF-8 diagnostic positions."""
        start, column = tokens[0].start
        end, last = tokens[-1].end
        lines = self.lines[start - 1 : end]
        lines[-1] = lines[-1][:last]
        lines[0] = lines[0][column:]
        offset = len(self.lines[start - 1][:column].encode())
        inserted = {}
        if condition:
            # Work backwards so earlier token coordinates stay valid. Only operator
            # tokens change, never characters in strings or comments.
            for token in reversed(tokens):
                if token.string != "=":
                    continue
                row, col = token.start
                row -= start
                if row == 0:
                    col -= column
                line = lines[row]
                if line.startswith("=<", col):
                    lines[row] = line[:col] + "<=" + line[col + 2 :]
                else:
                    lines[row] = line[:col] + "==" + line[col + 1 :]
                    inserted.setdefault(row, []).append(len(line[:col].encode()) + 1)
            for row, positions in inserted.items():
                inserted[row] = [p + i for i, p in enumerate(reversed(positions))]
        if expression:
            lines[0] = "(" + lines[0]
            lines[-1] += ")"
        lines[-1] += suffix

        def original(row, col):
            if row == 0 and expression:
                col = max(0, col - 1)
            col -= bisect_right(inserted.get(row, ()), col)
            return start + row, col + (offset if row == 0 else 0)

        try:
            tree = ast.parse("\n".join(lines), mode="eval" if expression else "exec")
        except SyntaxError as exc:
            row = (exc.lineno or 1) - 1
            prefix = (exc.text or "")[: max(0, (exc.offset or 1) - 1)]
            raise CompileError(exc.msg, *original(row, len(prefix.encode())), self.origin) from None

        for node in ast.walk(tree):
            if hasattr(node, "lineno"):
                node.lineno, node.col_offset = original(node.lineno - 1, node.col_offset)
                node.origin = self.origin
                if node.end_lineno is not None:
                    node.end_lineno, node.end_col_offset = original(
                        node.end_lineno - 1, node.end_col_offset
                    )
        if expression:
            return tree.body
        if len(tree.body) != 1:
            self.error(tokens[0], "tek komut bekleniyor")
        return tree.body[0]

    def simple(self, tokens):
        if (
            len(tokens) == 3
            and tokens[1].string in ("+", "-")
            and tokens[1].string == tokens[2].string
            and tokens[1].end == tokens[2].start
        ):
            op = ast.Add() if tokens[1].string == "+" else ast.Sub()
            name = self.fragment(tokens[:1], expression=True)
            if not isinstance(name, ast.Name):
                self.error(tokens[0], "sayaç adı bekleniyor")
            name.ctx = ast.Store()
            one = self.locate(ast.Constant(value=1), tokens[1])
            return self.locate(ast.AugAssign(target=name, op=op, value=one), tokens[0])
        return self.fragment(tokens)

    def loop(self, tokens, body):
        header = tokens[1:-1]
        parts = [[]]
        depth = 0
        for token in header:
            if token.string in ("(", "["):
                depth += 1
            elif token.string in (")", "]"):
                depth -= 1
            if not depth and token.string == ",":
                parts.append([])
            else:
                parts[-1].append(token)
        if len(parts) == 1 and len(header) >= 3 and header[1].string == "in":
            name = self.fragment(header[:1], expression=True)
            if not isinstance(name, ast.Name):
                fail(name, "for için tek değişken bekleniyor")
            name.ctx = ast.Store()
            seq = self.fragment(header[2:], expression=True)
            return ast.For(target=name, iter=seq, body=body, orelse=[])
        if len(parts) != 3 or not all(parts) or any(t.string == ";" for t in header):
            self.error(tokens[0], "for biçimi: " + HEADERS["for"])
        initial = self.fragment(parts[0])
        if isinstance(initial, ast.Assign) and len(initial.targets) == 1:
            target = initial.targets[0]
        elif isinstance(initial, ast.AnnAssign) and initial.value is not None:
            target = initial.target
        else:
            fail(initial, "for başlangıcında sayaç ataması bekleniyor")
        if not isinstance(target, ast.Name):
            fail(target, "sayaç adı bekleniyor")
        step = self.simple(parts[1])
        if not (
            isinstance(step, ast.AugAssign)
            and isinstance(step.target, ast.Name)
            and step.target.id == target.id
            and isinstance(step.op, (ast.Add, ast.Sub))
        ):
            fail(step, "aynı sayaç için ++, --, += veya -= bekleniyor")
        test = self.fragment(parts[2], expression=True, condition=True)
        return CountedFor(initial, step, test, body)

    def block(self, tokens):
        first = tokens[0]
        if not self.at("{") or tokens[-1].string == ":":
            self.error(first, "Retak blok biçimi: " + HEADERS[first.string])
        opening = self.take()[0]
        body = self.statements()
        if not self.at("}"):
            self.error(opening, "'}' eksik")
        self.take()
        return body

    def statement(self, tokens):
        first = tokens[0]
        kind = first.string
        if kind not in HEADERS:
            if kind == "{" or self.at("{"):
                self.error(first, "beklenmeyen blok")
            return self.simple(tokens)
        if kind in ("else", "elif"):
            self.error(first, "if bloğundan sonra " + HEADERS[kind] + " bekleniyor")
        # The outer parentheses must contain the entire condition or loop
        # header. A colon outside them cannot introduce a Python suite.
        depth = 0
        for token in tokens[1:-1]:
            if token.string in ("(", "["):
                depth += 1
            elif token.string in (")", "]"):
                depth -= 1
            if depth == 0 and (token.string == ":" or kind not in ("def", "class")):
                self.error(first, "Retak blok biçimi: " + HEADERS[kind])
        if kind in ("def", "class"):
            body = self.block(tokens)
            if kind == "class" and not body:
                self.error(first, "kayıt için en az bir alan bekleniyor")
            node = self.fragment(tokens, suffix=": pass")
            if not isinstance(node, (ast.FunctionDef, ast.ClassDef)):
                self.error(first, HEADERS[kind])
            node.body = body
            return node
        if len(tokens) < 4 or tokens[1].string != "(" or tokens[-1].string != ")":
            self.error(first, "Retak blok biçimi: " + HEADERS[kind])
        body = self.block(tokens)
        if kind == "for":
            return self.locate(self.loop(tokens[1:], body), first)
        test = self.fragment(tokens[1:], expression=True, condition=True)
        if kind == "while":
            return self.locate(ast.While(test=test, body=body, orelse=[]), first)
        other = []
        if self.at("else"):
            branch = self.take()
            if len(branch) == 1:
                other = self.block(branch)
            elif branch[1].string == "if":
                other = [self.statement(branch[1:])]
            else:
                self.error(branch[1], "else { ... } veya else if (koşul) { ... } bekleniyor")
        return self.locate(ast.If(test=test, body=body, orelse=other), first)

    def statements(self):
        result = []
        while self.current and not self.at("}"):
            result.append(self.statement(self.take()))
        return result


def parse(source: str, filename: str) -> ast.Module:
    parser = Parser(expand(source, filename), filename)
    parser.origin = filename, source
    return ast.Module(body=parser.statements(), type_ignores=[])
