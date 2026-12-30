"""Resolve local Retak modules at compile time, without importing Python code."""

import ast
from pathlib import Path

from .model import BUILTINS, CompileError, fail


def parse(source: str, filename: str) -> ast.Module:
    try:
        tree = ast.parse(source, mode="exec")
    except SyntaxError as error:
        prefix = (error.text or "")[: max(0, (error.offset or 1) - 1)]
        raise CompileError(
            error.msg, error.lineno or 1, len(prefix.encode()), (filename, source)
        ) from None
    for node in ast.walk(tree):
        if hasattr(node, "lineno"):
            node.origin = (filename, source)
    return tree


class Qualify(ast.NodeTransformer):
    """Use names containing dots internally. No local identifier can forge them."""

    def __init__(self, prefix, definitions, imports, namespaces):
        self.prefix = prefix
        self.definitions = definitions
        self.imports = imports
        self.namespaces = namespaces

    def check_local(self, name, node):
        if (
            name in BUILTINS
            or name in self.imports
            or name in self.namespaces
            or name in self.definitions
        ):
            fail(node, f"'{name}' adı zaten tanımlı")

    def visit_arg(self, node):
        self.check_local(node.arg, node)
        node.arg = self.prefix + node.arg
        return self.generic_visit(node)

    def visit_Name(self, node):
        if isinstance(node.ctx, ast.Store):
            self.check_local(node.id, node)
            node.id = self.prefix + node.id
        elif node.id in self.namespaces:
            fail(node, "modül adı bir üye ile kullanılmalı")
        elif node.id not in BUILTINS:
            node.id = self.imports.get(node.id, self.prefix + node.id)
        return node

    def visit_Attribute(self, node):
        path = []
        base = node.value
        while isinstance(base, ast.Attribute):
            path.append(base.attr)
            base = base.value
        namespace = ".".join([base.id, *reversed(path)]) if isinstance(base, ast.Name) else None
        if namespace in self.namespaces:
            members = self.namespaces[namespace]
            if node.attr not in members:
                fail(node, f"modülde '{node.attr}' bulunamadı")
            if not isinstance(node.ctx, ast.Load):
                fail(node, "modül üyesine atama yapılamaz")
            result = ast.copy_location(ast.Name(id=members[node.attr], ctx=ast.Load()), node)
            result.origin = node.origin
            return result
        return self.generic_visit(node)

    def visit_ClassDef(self, node):
        # A field's name belongs to the record, not the enclosing module.
        for field in node.body:
            if isinstance(field, ast.AnnAssign):
                field.annotation = self.visit(field.annotation)
        return node


class Loader:
    def __init__(self, source: str, filename: str):
        entry = Path(filename).resolve()
        self.root = entry.parent
        self.loading = [entry]
        self.loaded = {}
        self.body = []
        self.collect(parse(source, filename), "")

    def load(self, module, node):
        path = self.root.joinpath(*module.split(".")).with_suffix(".rtk")
        try:
            path = path.resolve()
            if not path.is_relative_to(self.root) or not path.is_file():
                fail(node, f"Import: yerel modül bulunamadı '{module}'")
            if path in self.loading:
                chain = " -> ".join(p.name for p in [*self.loading, path])
                fail(node, f"döngüsel modül bağımlılığı: {chain}")
            if path in self.loaded:
                return self.loaded[path]
            source = path.read_text(encoding="utf-8")
        except (OSError, UnicodeError, RuntimeError) as exc:
            fail(node, f"'{module}' modülü okunamadı: {exc}")
        self.loading.append(path)
        exports = self.collect(parse(source, str(path)), module + ".")
        self.loading.pop()
        self.loaded[path] = exports
        return exports

    def collect(self, tree, prefix):
        declarations, imports, namespaces = {}, {}, {}
        statements = []

        def reserve(name, node):
            if name in BUILTINS or name in declarations or name in imports or name in namespaces:
                fail(node, f"'{name}' adı zaten tanımlı")

        for node in tree.body:
            if isinstance(node, ast.Import):
                for alias in node.names:
                    name = alias.asname or alias.name
                    reserve(name, node)
                    namespaces[name] = self.load(alias.name, node)
            elif isinstance(node, ast.ImportFrom):
                if node.level or not node.module:
                    fail(node, "modül yolunu ana dosyanın dizininden belirtin")
                members = self.load(node.module, node)
                for alias in node.names:
                    name = alias.asname or alias.name
                    reserve(name, node)
                    if alias.name not in members:
                        fail(node, f"'{node.module}' içinde '{alias.name}' bulunamadı")
                    imports[name] = members[alias.name]
            else:
                if isinstance(node, (ast.FunctionDef, ast.ClassDef)):
                    reserve(node.name, node)
                    declarations[node.name] = prefix + node.name
                    node.name = prefix + node.name
                elif prefix:
                    fail(node, "modül düzeyinde yalnızca import, def ve class kullanılabilir")
                statements.append(node)
        qualify = Qualify(prefix, declarations, imports, namespaces)
        self.body.extend(qualify.visit(stmt) for stmt in statements)
        return declarations
