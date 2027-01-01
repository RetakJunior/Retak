# Retak for Visual Studio Code

Run a Retak program, check a stylesheet or open a live web preview from the editor toolbar. Each file type has its own pixel fox in the Explorer and editor tabs.

| Fox | File | What goes inside |
| --- | --- | --- |
| Orange | `.rtk` | Retak programs, desktop apps and HTML pages |
| Blue | `.rtks` | Styles and theme variables that compile to CSS |
| Gold | `.rtkjs` | Browser events that compile to JavaScript |

[Learn Retak](https://retakjunior.github.io/Retak/) · [Try the playground](https://retakjunior.github.io/Retak/#editor) · [Browse examples](https://github.com/RetakJunior/Retak/tree/main/examples) · [forAI reference](https://retakjunior.github.io/Retak/forAI/)

## Run your first program

Open a local folder you trust. Save this as `hello.rtk` and click **▶** in the editor toolbar.

```retak
for (i = 1, i++, i =< 3) {
    print(i * i)
}
```

You should see `1`, `4` and `9` on separate lines in the integrated terminal. If the command cannot find Retak, follow the installation steps below.

## Install

Running, checking, testing and previewing require the Retak compiler. On Linux x86-64, install Python 3.11 or later, GCC or Clang, and the C development headers. Make sure the VS Code `code` command is available.

**From the Linux bundle** — Extract [Retak-0.7.0-linux.zip](https://retakjunior.github.io/Retak/Retak-0.7.0-linux.zip) and run these commands in the folder containing `install.py`.

```sh
python3 install.py --vscode
~/.local/bin/retak --version
```

**From source** — In the [Retak repository](https://github.com/RetakJunior/Retak), run the following commands.

```sh
make package
python3 -m zipfile -e dist/Retak-0.7.0-linux.zip build/setup
python3 build/setup/Retak-0.7.0-linux/install.py --vscode
```

**Already have the compiler?** Select **Extensions → … → Install from VSIX…** and choose `retak.vsix`. The extension looks for `~/.local/bin/retak` first, then searches your `PATH`.

## Editor commands

Press **Ctrl+Shift+P** and type `Retak`. The command titles are in Turkish. The extension saves the active file before starting a task.

| Command | Action |
| --- | --- |
| **Dosyayı çalıştır** (▶) | Compile and run the active `.rtk` file. |
| **Dosyayı denetle** (✓) | Check any of the three file types. Open **Problems** with **Ctrl+Shift+M** to jump to reported errors. |
| **Web önizlemesini aç** (globe) | Start a local server and open the page in your browser. Stop it with **Ctrl+C** in the task terminal. |
| **Proje testlerini çalıştır** | Run the project tests in the workspace folder containing the active file. |

In a `.rtk` file, type `for`, `forin`, `if`, `while` or `def` and press **Ctrl+Space** for snippets. Use `pencere` for a desktop window, `web` for a page or `webopen` for an inline HTML block.

## Build a page with all three files

Save these files in the same folder. Keep the names aligned so the globe button can find `index.rtk` from either companion file.

**1. Create the page in `index.rtk`**

```retak
import retak.web as web

web.open {
    <!doctype html>
    <html lang="en">
    <meta charset="utf-8">
    <title>Meet Retak</title>
    <link rel="stylesheet" href="index.css">
    <script defer src="index.js"></script>
    ?name = "Ada"
    <h1 id="greeting">Hello, ?name!</h1>
    <button id="wave">Wave back</button>
    </html>
}
```

**2. Give the button a fox-orange background in `index.rtks`**

```css
@theme default {
    $fox: #ff7029;
}
body { margin: 3rem; font: 18px system-ui; }
button { background: $fox; padding: 0.6rem 1rem; border: 0; cursor: pointer; }
```

**3. Handle the click in `index.rtkjs`**

```retak
on("wave", "click") {
    text("greeting", "The fox waves back!")
}
```

Click the **globe** and then **Wave back**. The heading changes from “Hello, Ada!” to “The fox waves back!” Retak generates the `index.css` and `index.js` files referenced by the page.

## Troubleshooting

- **Generic file icons** — Run **Developer: Reload Window** after updating. If the icons are still missing, open **Preferences: File Icon Theme** and try **Seti (Visual Studio Code)**. Some themes override language icons.
- **Missing toolbar buttons** — Check the language mode in the status bar. Commands require local files in a trusted workspace.
- **Preview cannot find the page** — Save all three files and check their names. For example, `shop.rtks` and `shop.rtkjs` need a sibling `shop.rtk`.

[Language guide](https://github.com/RetakJunior/Retak/blob/main/docs/DIL.md) · [Web guide](https://github.com/RetakJunior/Retak/blob/main/docs/WEB.md) · [Report an issue](https://github.com/RetakJunior/Retak/issues)
