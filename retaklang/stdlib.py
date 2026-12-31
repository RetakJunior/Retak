"""Typed, opt-in native modules. @ cannot occur in a source identifier."""

from . import desktop

SIGNATURES = {
    "desktop": desktop.SIGNATURES,
    "web": {
        "method": ("str",),
        "path": ("str",),
        "is_static": ("bool",),
        "query": ("str", "str"),
        "form": ("str", "str"),
        "status": ("void", "i64"),
        "html": ("void", "str"),
        "text": ("void", "str"),
        "show": ("void", "str"),
    },
    "sqlite": {
        "execute": ("void", "str", "list[str]"),
        "query": ("list[str]", "str", "list[str]"),
    },
}
EXPORTS = {
    "retak." + module: {name: f"@{module}.{name}" for name in members}
    for module, members in SIGNATURES.items()
}
FUNCTIONS = {
    f"@{module}.{name}": (module, name, signature)
    for module, members in SIGNATURES.items()
    for name, signature in members.items()
}
PREFIXES = {"desktop": "rk_ui", "web": "rk_web", "sqlite": "rk_sqlite"}
SQLITE = "#define RK_SQLITE 1\n"
WEB = "#define RK_WEB 1\n"
