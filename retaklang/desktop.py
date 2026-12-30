"""Typed standard module. Private symbols cannot collide with local .rtk modules."""

INT = "i64"
STR = "str"
BOOL = "bool"
VOID = "void"
SIGNATURES = {
    "window": (VOID, STR, INT, INT),
    "close": (VOID,),
    "frame": (BOOL, INT),
    "time_ms": (INT,),
    "pressed": (BOOL, STR),
    "down": (BOOL, STR),
    "mouse_x": (INT,),
    "mouse_y": (INT,),
    "mouse_down": (BOOL,),
    "clicked": (BOOL,),
    "clear": (VOID, INT),
    "rect": (VOID, INT, INT, INT, INT, INT, INT),
    "circle": (VOID, INT, INT, INT, INT),
    "line": (VOID, INT, INT, INT, INT, INT, INT),
    "text": (VOID, INT, INT, STR, INT, INT),
    "number": (VOID, INT, INT, INT, INT, INT),
    "button": (INT, INT, INT, INT, INT, STR),
    "input": (INT, INT, INT, INT, INT, STR),
    "value": (STR, INT),
    "set_value": (VOID, INT, STR),
    "focus": (VOID, INT),
    "primary": (VOID, INT),
    "activated": (BOOL, INT),
}
EXPORTS = {name: "@desktop." + name for name in SIGNATURES}
FUNCTIONS = {symbol: (name, SIGNATURES[name]) for name, symbol in EXPORTS.items()}

MARKER = "#define RK_DESKTOP 1\n"
LIBRARIES = ["gtk-3.so.0", "gdk-3.so.0", "gobject-2.0.so.0", "cairo.so.2"]
