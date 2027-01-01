"""Collect declarations before checking bodies, including forward calls."""

import ast

from .model import ALIASES, BUILTINS, C_TYPES, INTEGERS, Function, fail, integer
from .modules import Loader
from .ownership import aggregate_helpers, list_helpers
from .stdlib import NODE, V2, V3


class Program:
    def __init__(self, source: str, filename: str):
        self.c_types = C_TYPES.copy()
        self.sizes = {t: int(t[1:]) // 8 for t in INTEGERS}
        self.sizes.update(bool=1, str=16, f64=8)
        self.managed = {"str"}
        self.lists: dict[str, str] = {}
        self.records: dict[str, dict[str, str]] = {}
        self.arrays: dict[str, tuple[str, int]] = {}
        self.typedefs: list[str] = []
        self.functions: dict[str, Function] = {}
        self.script: list[ast.stmt] = []
        tree = Loader(source, filename)
        self.game = tree.game
        if self.game:
            self.c_types.update({NODE: "int64_t", V2: "rk_vec2", V3: "rk_vec3"})
            self.sizes.update({NODE: 8, V2: 16, V3: 24})
            for t, axes in ((V2, "xy"), (V3, "xyz")):
                self.records[t] = dict.fromkeys(axes, "f64")
        for node in tree.body:
            if isinstance(node, ast.ClassDef):
                self.record(node)
            elif not isinstance(node, ast.FunctionDef):
                self.script.append(node)
        for node in tree.body:
            if isinstance(node, ast.FunctionDef):
                self.function(node)
        if "main" in self.functions:
            entry = self.functions["main"]
            if self.script:
                fail(self.script[0], "main ile üst düzey komutlar birlikte kullanılamaz")
            if entry.params or entry.result not in ("void", "i32", "i64"):
                fail(entry.node, "main parametre almaz, dönüş tipi None, i32 veya int olmalı")

    def available(self, name: str, node: ast.AST):
        if name in BUILTINS or name in self.records or name in self.functions:
            fail(node, f"'{name}' adı zaten tanımlı")

    def annotation(self, node: ast.expr) -> str:
        if isinstance(node, ast.Name):
            t = ALIASES.get(node.id, node.id)
            if t in self.c_types and t != "void":
                return t
        if isinstance(node, ast.Subscript):
            if isinstance(node.value, ast.Name) and node.value.id == "list":
                return self.list_type(self.annotation(node.slice))
            element = self.annotation(node.value)
            size = integer(node.slice)
            if size is None or size <= 0:
                fail(node.slice, "dizi uzunluğu pozitif bir tam sayı sabiti olmalı")
            return self.array(node, element, size)
        fail(node, "geçersiz veya bilinmeyen tip")

    def define(self, node: ast.AST, name: str, fields: str, size: int):
        if size > 65536:
            fail(node, "tek bir değerin boyutu 64 KiB sınırını aşıyor")
        self.sizes[name] = size
        symbol = f"rk_type{len(self.typedefs)}"
        self.typedefs.append(f"typedef struct {{ {fields} }} {symbol};")
        self.c_types[name] = symbol

    def list_type(self, element: str) -> str:
        t = f"list[{element}]"
        if t not in self.lists:
            symbol = f"rk_list{len(self.lists)}"
            self.lists[t] = element
            self.c_types[t] = symbol
            self.sizes[t] = 8
            self.managed.add(t)
            self.typedefs.append(
                list_helpers(symbol, self.c_types[element], element in self.managed)
            )
        return t

    def array(self, node: ast.AST, element: str, size: int) -> str:
        t = f"{element}[{size}]"
        if t not in self.arrays:
            self.define(
                node, t, f"{self.c_types[element]} items[{size}];", self.sizes[element] * size
            )
            self.arrays[t] = (element, size)
            if element in self.managed:
                self.managed.add(t)
                child = self.c_types[element]
                loop = f"for (size_t i=0; i<{size}; ++i)"
                self.typedefs.append(
                    aggregate_helpers(
                        self.c_types[t],
                        f"{loop} {child}_keep(v.items[i]);",
                        f"{loop} {child}_drop(&v->items[i]);",
                    )
                )
        return t

    def record(self, node: ast.ClassDef):
        self.available(node.name, node)
        if node.bases or node.keywords or node.decorator_list or getattr(node, "type_params", []):
            fail(node, "kayıt yalnızca tipli alanlardan oluşur")
        fields = {}
        declarations = []
        size = 0
        for field in node.body:
            if not (
                isinstance(field, ast.AnnAssign)
                and isinstance(field.target, ast.Name)
                and field.value is None
                and field.simple
            ):
                fail(field, "kayıt alanı için 'ad: tip' bekleniyor")
            key = field.target.id
            if key in fields:
                fail(field, f"'{key}' alanı zaten tanımlı")
            t = self.annotation(field.annotation)
            declarations.append(f"{self.c_types[t]} f{len(fields)};")
            fields[key] = t
            # Round up each field for a conservative size bound on 64-bit hosts.
            size += (self.sizes[t] + 7) // 8 * 8
        self.define(node, node.name, " ".join(declarations), size)
        self.records[node.name] = fields
        keep, drop = [], []
        for i, t in enumerate(fields.values()):
            if t in self.managed:
                keep.append(f"{self.c_types[t]}_keep(v.f{i});")
                drop.append(f"{self.c_types[t]}_drop(&v->f{i});")
        if keep:
            self.managed.add(node.name)
            self.typedefs.append(
                aggregate_helpers(self.c_types[node.name], " ".join(keep), " ".join(drop))
            )

    def function(self, node: ast.FunctionDef):
        self.available(node.name, node)
        args = node.args
        if (
            node.decorator_list
            or getattr(node, "type_params", [])
            or args.defaults
            or args.posonlyargs
            or args.vararg
            or args.kwarg
            or args.kwonlyargs
        ):
            fail(node, "yalnızca tipli, konumsal parametreler desteklenir")
        params = []
        names = set()
        for arg in args.args:
            if arg.annotation is None:
                fail(arg, f"'{arg.arg}' parametresi için tip gerekli")
            if arg.arg in names:
                fail(arg, f"yinelenen parametre '{arg.arg}'")
            names.add(arg.arg)
            params.append((arg.arg, self.annotation(arg.annotation)))
        ret = node.returns
        result = "void"
        if ret is not None and not (isinstance(ret, ast.Constant) and ret.value is None):
            result = self.annotation(ret)
        symbol = f"rk_fn{len(self.functions)}"
        self.functions[node.name] = Function(node, symbol, params, result)

    def signature(self, fn: Function) -> str:
        args = ["size_t rk_budget"]
        args.extend(f"{self.c_types[t]} p{i}" for i, (_, t) in enumerate(fn.params))
        return f"static {self.c_types[fn.result]} {fn.symbol}({', '.join(args)})"
