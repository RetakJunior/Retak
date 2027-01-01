# Retak forAI

English language reference for Retak 0.8.0. This is a self-contained guide for writing, reviewing and repairing Retak code. Target the installed compiler version. The native compiler, browser event language and learning playground have different capabilities.

## First program

Save this program as `main.rtk`. Running `retak main.rtk` prints `Total 12` followed by a newline. With the exception of the two named module files, each Retak block in this guide starts a separate program.

```retak
def sum_even(limit: int) -> int {
    total = 0
    for (i = 1, i++, i =< limit) {
        if (i % 2 = 0) {
            total += i
        }
    }
    return total
}

answer = sum_even(6)
assert answer == 12
print("Total " + str(answer))
```

For a coding assistant, start by choosing a target. A program, module, test, desktop app or web entry uses `.rtk`. A web stylesheet uses `.rtks`. A browser event file uses `.rtkjs`. Keep the same stem for a web entry and its companions. Use a separate code block for each file and include the command to run it. State which checks actually ran.

## Toolchain and commands

The experimental native target is Linux x86-64. The compiler frontend requires Python 3.11 or newer. Native code generation emits C11 and uses GCC or Clang with C development headers. A compiled executable can run without the frontend. Desktop and database applications need the corresponding shared libraries.

```sh
git clone https://github.com/RetakJunior/Retak.git
cd Retak
./retak --version
make package
python3 -m zipfile -e dist/Retak-0.8.0-linux.zip build/setup
python3 build/setup/Retak-0.8.0-linux/install.py --vscode
```

Omit `--vscode` for the CLI alone. The installer writes `~/.local/bin/retak`. Add this directory to `PATH` if needed. In a checkout, `./retak` uses the current source. In VS Code the extension uses the installed compiler first. Check the version of each when behavior differs.

```sh
retak init demo
cd demo
retak check src/main.rtk
retak run -O2 src/main.rtk
retak build -O3 src/main.rtk -o demo
retak emit-c src/main.rtk -o demo.c
retak test
```

`check` validates the program without running it. `run` compiles a temporary binary. Place optimization flags before the source path when running, since later arguments belong to the program. Levels range from `-O0` to `-O3` with `-O2` as the default. Runtime checks remain active. `emit-c` helps inspect lowering. Edit the original Retak files to make lasting changes.

## Syntax and scope

Source is UTF-8. Identifiers may include letters such as `ğ` and `ı`. Names are case-sensitive. Use `#` for a comment. A new line separates statements. A semicolon can separate simple statements on one line. Use braces for blocks, parentheses around conditions, and a colon only where the syntax requires a type annotation. Use `pass` for a placeholder statement.

Initialize a variable on first assignment. Write `score = 0` to infer its type or `score: u16 = 0` to specify it. Later assignments must preserve the type. An inner block can update an outer variable. A local introduced inside the block is unavailable after it. Declare a result before branching if both paths must set it.

```retak
puan: u8 = 80
grade = "C"
if (puan >= 90) {
    grade = "A"
} else if (puan >= 75) {
    grade = "B"
} else {
    grade = "C"
}
assert grade == "B"
print(grade)
```

Inside `if`, `else if`, `while` and the counted loop condition, `=` tests equality and `=<` means less than or equal. These headers also accept `==` and `<=`. In ordinary expressions, including `assert`, use `==` and `<=`. An ordinary assignment uses `=`. Use `else if` rather than the Python keyword `elif`. Indentation is for readability.

## Types and numbers

Signed integers are `i8`, `i16`, `i32` and `i64`. Unsigned integers are `u8`, `u16`, `u32` and `u64`. The suffix is the bit width. `int` aliases `i64`. An unconstrained integer literal defaults to `i64`. A literal can take a narrower type from context if the value fits. Decimal, binary and hexadecimal integer notation are useful for counts, masks and colors.

`f64` and `float` mean a finite double. `bool` holds `True` or `False`. `str` is immutable UTF-8 text. `T[N]` is a fixed array, `list[T]` is a dynamic list and `class` declares a record. `None` is a return annotation for a function that produces no value.

```retak
a: u8 = 200
b: u8 = 100
total = u16(a) + u16(b)
ratio = f64(total) / 4.0
assert total == 300
assert ratio == 75.0
mask: u8 = 0b0011
assert (mask << 2) == 12
```

Convert operands before an operation that could overflow. Widening the result after `a + b` cannot repair an overflow in the addition. Integer casts check bounds. `int("-12")` and `u32("+12")` parse decimal text. Spaces, empty strings, trailing characters, negative unsigned input and out-of-range values fail. Integer-to-float conversions accept values from −2^53 through 2^53. Float-to-integer casts and parsing decimal strings with `float` are unavailable.

## Operators and decisions

Numbers support `+`, `-` and `*`. Use `/` for floats and `//` for integer floor division. Remainders follow floor division. `-7 // 3` gives `-3` and `-7 % 3` gives `2`. Zero divisors and non-finite floating results stop execution. Use `&`, `|`, `^`, `~`, `<<` and `>>` on integers. Shift counts must be nonnegative and less than the bit width. Left shifts check for negative inputs and overflow.

Compare numbers with `==`, `!=`, `<`, `<=`, `>` and `>=`. Text and booleans support equality and inequality. Conditions require a boolean. Split chained comparisons with `and`. Boolean `and` and `or` short-circuit. Use `not` to negate a boolean. Only the selected branch of `value if condition else fallback` is evaluated. Use parentheses to express grouping explicitly.

```retak
n = 0
safe = n != 0 and 12 // n > 2
assert not safe, "unexpected division"
label = "inside" if 0 <= n and n < 10 else "outside"
print(label)
```

## Loops

A counted loop has three comma-separated parts in this order — initialization, step, condition. The condition runs before each iteration. The step follows the body, including after `continue`. A `break` skips the step. Use the same integer counter for the assignment and step. Steps accept `i++`, `i--`, `i += amount` and `i -= amount`. A counter declared in the header is local. An existing counter retains its final value. Even the last increment must fit the counter type.

```retak
total = 0
for (i = 10, i -= 2, i > 0) {
    if (i = 6) { continue }
    total += i
}
assert total == 24
for (n in range(5, 0, -2)) { print(n) }
while (total > 20) { total-- }
assert total == 20
```

`range(stop)`, `range(start, stop)` and `range(start, stop, step)` exclude the stop value. Evaluate the bounds once at entry. Use a signed type for a negative step. A zero step is invalid. Iterate arrays and lists with `for (item in values)`. Use `for (i in range(len(values)))` when writing back by index.

## Functions and entry points

Annotate each parameter and declare the result with `-> T`. Return the promised type on every path. A function without a result can omit the arrow and use a bare `return`. Calls use positional arguments evaluated from left to right. Forward calls and recursion are supported. Functions cannot see variables created by top-level statements. Pass data as parameters.

```retak
def main() -> int {
    n = int(arg(0)) if argc() > 0 else 6
    if (n < 0) { return 2 }
    print(square(n))
    return 0
}

def square(n: int) -> int {
    return n * n
}
```

Choose top-level executable statements or a parameterless `main`. Mixing the two entry points fails. A `main` function may return nothing, `int` or `i32`. Use an exit code between 0 and 255. `argc()` excludes the executable name. `arg(0)` reads the first user argument as text. An invalid index fails. Save the example as `square.rtk` and run `retak run square.rtk 7` to print `49`.

## Text and output

Use single or double quotes, escaped characters such as `\n` and triple quotes for multiline literals. Text excludes NUL. `len(text)` counts Unicode code points. A visible symbol may contain several code points. String indexing, slicing and Python-style formatted strings are unavailable.

Version 0.6.2 adds `str(value)` for integers, finite floats, booleans and text. It uses the same scalar representation as `print`, including `True`, `False` and up to 17 significant digits for floats. Use `+` with two strings. `+=` replaces a variable with the combined text. Other variables keep their earlier value. Cast numbers explicitly. Lists, arrays and records require a choice of fields or elements to display.

```retak
name = "İpek"
line = "Hello " + name
before = line
line += " 🦊 " + str(42)
assert len(name) == 4
assert before == "Hello İpek"
print(line, str(True))
```

`print` accepts scalar arguments, separates them with spaces and adds a newline. Concatenating many growing strings repeatedly can copy a large amount of data. Prefer printing separate values or emitting successive web fragments. For a web response use the web output functions.

## Arrays and records

A literal such as `[1, 2]` infers a fixed array. Its length is positive and known at compile time. `[value] * N` evaluates the value once. `i32[3][2]` holds two rows with three integers each. Assigning or passing an array copies its values. Indexing is zero-based. Negative and out-of-bounds indices fail.

```retak
class Point {
    x: i32
    y: i32
}

points: Point[3] = [Point(0, 0)] * 3
for (i in range(len(points))) {
    points[i].x = i32(i)
}
snapshot = points
points[1].x = 99
assert snapshot[1].x == 1
print(points[1].x)
```

Declare record fields with explicit types. Define referenced record types first. Construct records with positional arguments in declaration order and use a dot for field access. A record stores fields and has value semantics. Put behavior in separate functions. A copied record containing a list still shares the list.

## Dynamic lists

Declare `xs: list[int] = []` or construct `list[int]()`. An annotated list supports `[value] * count` with a runtime count. Every element has the same type. Assignment and function calls share the list. `copy()` creates a shallow outer copy. Nested lists remain shared. Managed values are released automatically when their references go away.

```retak
scores: list[u8] = [80, 90]
scores.reserve(20)
alias = scores
snapshot = scores.copy()
alias[0] = 85
scores.append(95)
assert snapshot[0] == 80
assert scores.pop() == 95
for (score in snapshot) {
    scores.append(score)
}
assert len(alias) == 4
scores.clear()
assert len(alias) == 0
```

`append(value)` adds one element. `pop()` removes and returns the last element. `clear()` releases all elements while retaining capacity. `reserve(n)` requests capacity without changing length. Negative capacity and popping an empty list fail. Iteration checks the original length before fetching the next item. Iterate a copy if the body needs to add or remove items.

## Modules and imports

Use an entry file and local modules under its directory. A dotted module such as `geometry.area` resolves to `geometry/area.rtk` from the entry directory. All modules use that same root even when launched from another working directory. Each module loads once. Imports are explicit. Cycles, escaping the root, duplicate names and re-exporting another module's imports are unsupported.

Save the following definition as `mathbox.rtk`. Imported modules contain imports, record definitions and functions only.

```retak
def twice(n: int) -> int {
    return n * 2
}
```

Save this entry as `main.rtk` next to `mathbox.rtk`.

```retak
import mathbox as m
from mathbox import twice as double
assert m.twice(3) == 6
print(double(4))
```

The built-in module names are `retak.desktop`, `retak.web` and `retak.sqlite`. Python packages cannot be imported. File functions are built in directly.

## Files and tests

Native paths resolve from the program's working directory. In VS Code this is usually the active file's directory. Absolute paths and parent components are allowed. The final path component must identify a regular file for reading. Directories, special files and final symbolic links are rejected. Run only trusted programs with access to your files.

```retak
path = "retak-demo.txt"
if (not file_exists(path)) {
    write_text(path, "one\n")
    append_text(path, "two\n")
    assert read_text(path) == "one\ntwo\n"
}
```

`file_exists(path)` checks whether a regular file exists. A separate check and write can race. `read_text(path)` reads the whole file as UTF-8. `write_text(path, text)` creates or replaces a file through a temporary file in the same directory. `append_text(path, text)` creates a missing file or appends the exact text. An append failure can leave partial output. No newline is added automatically.

Use `assert condition` or `assert condition, "message"` in a file named `test_something.rtk`. `retak test` discovers matching files in the project root and directly in `src` and `tests`. Each runs in a separate temporary working directory with a 30-second execution limit. Keep modules beside the test entry. A failure sets a nonzero result while the remaining tests continue.

## Web templates

For a working web project save the next three blocks as `index.rtk`, `index.rtks` and `index.rtkjs` in one directory. First, create the page. Import `retak.web as web` to use `web.open`. Put the opener, each control header and closing brace on their own lines. Inside the block a line starting with `?name = expression` assigns a variable. Write `?name` or `?record.field` between tags to display escaped scalar text. Write `??` for a literal question mark. Assign complex expressions before displaying them.

```retak
import retak.web as web

web.open {
    <!doctype html>
    <html lang="en">
    <head>
        <meta charset="utf-8">
        <title>Fox club</title>
        <link rel="stylesheet" href="index.css">
        <script defer src="index.js"></script>
    </head>
    <body>
        ?visitor = web.query("name")
        if (visitor = "") {
            <h1>Hello, visitor!</h1>
        } else {
            <h1>Hello, ?visitor!</h1>
        }
        <ul>
        for (i = 1, i++, i =< 3) {
            <li>Fox ?i</li>
        }
        </ul>
        <button id="switch">Switch theme</button>
        <p id="state">Day</p>
    </body>
    </html>
}
```

The template supports nested `if`, `else if`, `else`, `while` and `for`. Rendering happens during a static build or for each server request. Dynamic values belong in HTML text. Keep attributes, URLs, scripts and styles static. Use `web.html(literal)` for trusted literal markup, `web.text(text)` for escaped strings and `web.show(value)` for escaped text, numbers or booleans. Web output and `print` cannot share the same program.

## Styles in .rtks

Write ordinary CSS with optional top-level themes. Declare referenced variables in `@theme default`. Other named themes override selected variables through the root element's `data-theme` attribute. A reference such as `$paper` compiles to `var(--paper)`. Comments and quoted strings keep their contents. Duplicate definitions and nested theme rules fail. The compiler checks theme structure and references. The browser handles CSS layout.

```rtks
@theme default { $paper: #fff8ef; $ink: #262338; }
@theme night { $paper: #262338; $ink: #fff8ef; }
body {
    margin: 3rem auto;
    width: min(90%, 42rem);
    background: $paper;
    color: $ink;
    font: 18px system-ui;
}
button { background: #ff7029; padding: 0.6rem 1rem; border: 0; }
```

## Browser events in .rtkjs

The browser language compiles to JavaScript. Use `on("id", "event")` with a literal element ID and one of `click`, `input`, `change`, `submit` or `keydown`. The handler is skipped if its initial target is missing. Make sure other referenced elements exist. Load the generated script with `defer` so the page is available.

```rtkjs
on("switch", "click") {
    if (theme() = "default") {
        set_theme("night")
        text("state", "Night")
    } else {
        set_theme("default")
        text("state", "Day")
    }
}
```

Expressions include quoted text, `theme()`, `value("id")` and `has("id", "class")`. Branch with `if`, `else if`, `else`, equality, inequality or `not`. `text("id", expression)` sets plain text. `focus("id")` moves focus. `add("id", "class")`, `remove("id", "class")` and `toggle("id", "class")` change classes. `set_theme("name")` selects a theme. `prevent()` cancels the event's default action. Keep native functions, arbitrary JavaScript and npm imports out of this event file.

## HTTP and deployment

Run these commands from the directory with the three web files. Stop a running server with Ctrl+C before starting the next command.

```sh
retak check index.rtk
retak check index.rtks
retak check index.rtkjs
retak web dev index.rtk --open
retak web serve index.rtk --port 8000
retak web build index.rtk -o build/site
retak web pack index.rtk -o build/server
python3 build/server/app.py
```

`dev` watches the project and reloads the page. `serve` compiles once. Both listen locally and accept `--open`, `--port` and `--db`. Try `http://localhost:8000/?name=Ada` during the serve step. The heading should greet Ada. Click the button to change the theme and label.

`build` executes trusted source to produce a static `index.html`. The output stylesheet and script names are always `index.css` and `index.js`. Static output has no incoming request or persistent server. `pack` creates a WSGI application with a native handler and assets. Use a compatible Linux server for that handler.

`web.is_static()` distinguishes static rendering. `web.method()` returns the HTTP method, `web.path()` the path, `web.query("key")` a URL parameter and `web.form("key")` a form value. Missing fields yield empty text. HEAD follows GET with the body suppressed. POST expects a same-origin URL-encoded form, Origin and Content-Length. Limits include 8 KiB for a query, 32 KiB for a form and 64 distinct fields in each. File uploads are unavailable.

Call `web.status(code)` once before output if changing the default 200. Supported codes are 200, 201, 303, 400, 403, 404, 405 and 422. A 303 redirects to `/` after a successful submission. A request starts a native process with a five-second time limit and an 8 MiB response ceiling.

## SQLite

Use `import retak.sqlite as db` with the SQLite shared library installed. The standalone database defaults to `retak.sqlite3`. Set `RETAK_DATABASE` to choose a separate path. Run this example in a fresh directory. On the web, guard database work with `if (not web.is_static())` and render with `web.text`.

```retak
import retak.sqlite as db

db.execute("CREATE TABLE IF NOT EXISTS notes (body TEXT NOT NULL)", [])
db.execute("INSERT INTO notes VALUES (?)", ["Fox"])
rows = db.query("SELECT body FROM notes WHERE body = ?", ["Fox"])
assert len(rows) > 0
print(rows[0])
```

Pass exactly one SQL statement as a string literal. Bind values to `?` placeholders with a `list[str]`. `execute` accepts statements without result rows. `query` expects one column and returns `list[str]`. Use SQL `COALESCE` to handle NULL. A query is limited to 10,000 rows and 4 MiB of result data. Keep application data separate from published assets.

## Desktop and games

Linux desktop programs use `retak.desktop` with GTK 3 and Cairo. Run in a graphical session. Open one window, create controls once, then pump events with `frame`. Each frame handles input and presents the preceding drawing. Keep the loop responsive. Close the window after exiting the loop.

```retak
import retak.desktop as ui

ui.window("Fox counter", 480, 240)
button = ui.button(24, 140, 152, 44, "Add one")
ui.primary(button)
count = 0
while (ui.frame(60)) {
    if (ui.pressed("Escape")) { break }
    if (ui.activated(button)) { count++ }
    ui.clear(0x262338)
    ui.circle(42, 52, 14, 0xFF7029)
    ui.text(72, 62, "Count " + str(count), 28, 0xFFF4D7)
}
ui.close()
```

All numeric arguments and numeric results use `int`. Coordinates start at the top left and increase right and down. Colors use `0xRRGGBB`. `window(title, width, height)` accepts dimensions from 1 to 4096. `frame(fps)` accepts 1 to 240 and returns a boolean. `time_ms()` gives monotonic milliseconds. Compare two readings for elapsed time. `close()` releases the window.

`pressed(key)` reports the initial press, `down(key)` the held state. Example keys include `"Left"`, `"space"` and `"Escape"`. Read `mouse_x()` and `mouse_y()` for position. `clicked()` reports a new left click and `mouse_down()` a held left button.

Drawing calls are `clear(color)`, `rect(x, y, width, height, radius, color)`, `circle(x, y, radius, color)`, `line(x1, y1, x2, y2, thickness, color)`, `text(x, y, label, size, color)` and `number(x, y, integer, size, color)`. Text y is a baseline. Choose a rectangle radius between zero and half the shorter side.

`button(x, y, width, height, label)` and `input(x, y, width, height, hint)` return integer handles. Create up to 128 controls within window bounds. `value(input)` reads text, `set_value(input, text)` changes it and `focus(input)` requests focus. `primary(button)` sets the default action. Check `activated(handle)` for button activation or Enter in an input.

## Diagnostics and limits

Read diagnostics from the first failing file. Compile errors report a path, line and column followed by `hata`. Runtime failures include the file and line. `tanımsız` means undefined, `tip uyuşmazlığı` means type mismatch, `taşması` means overflow and `sınırı aşıldı` means a bound was exceeded. Correct the original source and repeat the check before running.

Native checks include integer overflow, invalid shifts, division by zero, invalid indices, empty pops, malformed UTF-8 and non-finite results. An assertion failure terminates the program. A single value has an estimated 64 KiB size limit. Active calls share a 1 MiB accounting budget for parameters, locals, temporaries and call overhead. Use dynamic lists for large collections. Ordinary native loops have no automatic time limit.

The Academy Playground runs the Retak parser and checker with a WebAssembly-hosted interpreter. It accepts up to 20 flat `.rtk` files and 100,000 serialized project characters. Output has a 65,536-character budget. It limits allocations and execution time. Virtual files and SQLite state reset per run. Use a local compiler for GTK, real files, HTTP requests, companion assets and native performance measurements.

## Review checklist

Before returning generated code, identify the entry file, check scope and return paths, verify explicit numeric conversions and check list aliasing. Rewrite C-style `for (int i = 0; i < n; i++)` as `for (i = 0, i++, i < n)`. Replace `if (count)` with a boolean comparison. Use `True` and `False`, `and` and `or`. Replace implicit string conversion with `str`. Avoid unsupported dictionaries, comprehensions, exceptions, inheritance, lambdas, arbitrary Python imports and raw pointer operations.

For text transformations test empty strings, non-ASCII data and boundary values. For collections test empty inputs and the last valid index. For a web project check each source file, build the static output, exercise events and test the request path separately. Keep untrusted values out of literal HTML and SQL. When describing a result, distinguish a successful type check, a successful build and an observed execution.

## Native games in Retak 0.8

Use `import retak.game as game` in a Godot project. This selects a native library target. Define `def physics(dt: float)` with seconds per physics step. Optional callbacks are `def start()` and `def contact(other: game.Node)`. All three return no value. Use the included Iki Ufuk project as a runnable example. Do not use top-level statements, main, file operations, desktop, web or SQLite in this target.

- Get a descendant by relative path with `game.node("Player")`. A Node is an opaque identity. Check it with `game.valid(body)` or compare a live node's name using `game.named(body, "Key")`.
- Construct `game.Vec2(x, y)` or `game.Vec3(x, y, z)` with floating point components. In 2D use `game.position2(body)`, `game.place2(body, position)`, `game.velocity2(body)` and `game.move2(body, velocity)`. In 3D use `game.position3(body)`, `game.place3(body, position)`, `game.velocity3(body)` and `game.move3(body, velocity)`. Move takes units per second, calls move_and_slide and returns a collision boolean. Only character bodies support velocity, motion, `game.on_wall(body)` and `game.grounded(body)`.
- Read mapped actions with `game.down("left")`, `game.pressed("jump")` or `game.axis("left", "right")`. Read simulation seconds with `game.time()`. Activate a camera with `game.camera(view)`.
- Share per-scene booleans with `game.set_flag("open", True)` and `game.flag("open")`. Emit a project event with `game.trigger("unlock")`. The host owns scene objects, action bindings and contact signal connections. Start the demo with `retak game run examples/iki_ufuk` using official Godot 4.4.1 x86-64.

Use `retak game edit PROJECT` for the Godot scene editor with the Retak dock. Run `retak game export PROJECT` for a native release directory. Install the matching 4.4.1 release template first.

- `game.text(label, message)` updates a Label, Label3D or Button. `game.animate(player, clip)` plays a named clip on an AnimationPlayer or AnimatedSprite. `game.sound(speaker)` plays a configured audio stream.
- `game.save_game("journey")` and `game.load_game("journey")` return a boolean. A slot name must be an identifier of up to 48 characters. Each slot stores the current scene flags and the JSON checkpoint supplied by the host. Saving rotates the previous valid file to a backup. A failed load leaves the live game intact.
