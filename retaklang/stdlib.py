"""Typed, opt-in native modules. @ cannot occur in a source identifier."""

from . import desktop

NODE, V2, V3 = "@game.Node", "@game.Vec2", "@game.Vec3"
GAME = {
    "text": ("void", NODE, "str"),
    "sound": ("void", NODE),
    "animate": ("void", NODE, "str"),
    "save_game": ("bool", "str"),
    "load_game": ("bool", "str"),
    "node": (NODE, "str"),
    "valid": ("bool", NODE),
    "named": ("bool", NODE, "str"),
    "down": ("bool", "str"),
    "pressed": ("bool", "str"),
    "axis": ("f64", "str", "str"),
    "time": ("f64",),
    "flag": ("bool", "str"),
    "set_flag": ("void", "str", "bool"),
    "on_wall": ("bool", NODE),
    "grounded": ("bool", NODE),
    "camera": ("void", NODE),
    "trigger": ("void", "str"),
    "position2": (V2, NODE),
    "position3": (V3, NODE),
    "place2": ("void", NODE, V2),
    "place3": ("void", NODE, V3),
    "velocity2": (V2, NODE),
    "velocity3": (V3, NODE),
    "move2": ("bool", NODE, V2),
    "move3": ("bool", NODE, V3),
}
SIGNATURES = {
    "game": GAME,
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
EXPORTS["retak.game"].update(Node=NODE, Vec2=V2, Vec3=V3)
FUNCTIONS = {
    f"@{module}.{name}": (module, name, signature)
    for module, members in SIGNATURES.items()
    for name, signature in members.items()
}
PREFIXES = {"game": "rk_game", "desktop": "rk_ui", "web": "rk_web", "sqlite": "rk_sqlite"}
SQLITE = "#define RK_SQLITE 1\n"
WEB = "#define RK_WEB 1\n"
