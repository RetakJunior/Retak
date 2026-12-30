"""Run only under Xvfb. Inspect actual pixels, input, and WM_DELETE_WINDOW."""

import os
import subprocess
import sys
import tarfile
import tempfile
import time
import unittest
from contextlib import contextmanager
from pathlib import Path

from Xlib import X, display, protocol

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from retaklang import __version__  # noqa: E402

ENV = {**os.environ, "GDK_BACKEND": "x11", "NO_AT_BRIDGE": "1", "GDK_SCALE": "1"}


def send(*args):
    return subprocess.check_output(["xdotool", *map(str, args)], timeout=8, text=True).strip()


class DesktopSmoke(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory(prefix="Retak masaüstü ")
        cls.addClassCleanup(temp.cleanup)
        folder = Path(temp.name)
        name = f"Retak-{__version__}-masaustu-linux-x86_64"
        with tarfile.open(ROOT / "dist" / f"{name}.tar.gz") as archive:
            for app in ("liste", "yilan"):
                binary = folder / app
                binary.write_bytes(archive.extractfile(f"{name}/{app}").read())
                binary.chmod(archive.getmember(f"{name}/{app}").mode)
        cls.folder = folder
        cls.screen = display.Display()
        cls.addClassCleanup(cls.screen.close)

    @contextmanager
    def launch(self, name):
        with subprocess.Popen(
            [self.folder / name],
            cwd=self.folder,
            env=ENV,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        ) as proc:
            try:
                wid = send("search", "--sync", "--onlyvisible", "--pid", proc.pid).splitlines()[0]
                self.window = self.screen.create_resource_object("window", int(wid))
                send("windowfocus", wid)
                yield
                atom = self.screen.intern_atom
                self.window.send_event(
                    protocol.event.ClientMessage(
                        window=self.window,
                        client_type=atom("WM_PROTOCOLS"),
                        data=(32, [atom("WM_DELETE_WINDOW"), X.CurrentTime, 0, 0, 0]),
                    )
                )
                self.screen.flush()
                output, errors = proc.communicate(timeout=4)
                self.assertEqual(proc.returncode, 0, (output, errors))
                self.assertNotIn("CRITICAL", errors)
            finally:
                if proc.poll() is None:
                    proc.kill()

    def pixel(self, x, y, expected, timeout=3):
        end = time.monotonic() + timeout
        while time.monotonic() < end:
            data = self.window.get_image(x, y, 1, 1, X.ZPixmap, 0xFFFFFF).data
            rgb = int.from_bytes(data[:3], "little")
            if rgb == expected:
                return
            time.sleep(0.02)
        self.fail(f"({x}, {y}) {rgb:#08x} != {expected:#08x}")

    def click(self, x, y):
        send("mousemove", "--window", self.window.id, x, y, "click", 1)

    def test_list(self):
        with self.launch("liste"):
            self.pixel(257, 270, 0x2059D2)
            self.click(82, 139)
            send("type", "Retak")
            self.click(469, 139)
            self.pixel(57, 197, 0xB5C3DA)
            self.click(114, 205)
            self.pixel(100, 96, 0x2059D2)
            self.click(425, 478)
            self.pixel(257, 270, 0x2059D2)
            self.click(82, 139)
            send("type", "Test")
            send("key", "Return")
            self.pixel(57, 197, 0xB5C3DA)

    def test_snake(self):
        with self.launch("yilan"):
            self.pixel(383, 291, 0xD1FF85)
            send("key", "space")
            self.pixel(513, 291, 0xD1FF85)  # first fruit
            send("key", "Up")
            self.pixel(513, 265, 0xD1FF85)
            send("key", "space")
            self.pixel(175, 185, 0x0B1D20)
            time.sleep(0.35)
            self.pixel(513, 265, 0xD1FF85)
            send("key", "r")
            self.pixel(383, 291, 0xD1FF85)
            send("key", "Right")
            self.pixel(643, 291, 0xD1FF85)
            self.pixel(175, 185, 0x0B1D20)  # wall collision

    def test_held_input(self):
        source = self.folder / "keys.rtk"
        source.write_text(
            """\
import retak.desktop as ui
ui.window("Keys", 240, 180)
while (ui.frame(60)) {
    ui.clear(0x224466)
    if (ui.down("a")) { ui.rect(0, 0, 40, 40, 0, 0xAA3311) }
    if (ui.mouse_down()) { ui.rect(40, 0, 40, 40, 0, 0x006611) }
}
""",
            encoding="utf-8",
        )
        exe = self.folder / "keys"
        subprocess.run([sys.executable, ROOT / "retak", "build", source, "-o", exe], check=True)
        with self.launch("keys"):
            self.pixel(10, 10, 0x224466)
            send("keydown", "a")
            send("mousemove", "--window", self.window.id, 95, 90, "mousedown", 1)
            self.pixel(10, 10, 0xAA3311)
            self.pixel(50, 10, 0x006611)
            send("keyup", "a")
            send("mouseup", 1)
            self.pixel(10, 10, 0x224466)
            self.pixel(50, 10, 0x224466)

    def test_values_and_guards(self):
        source = self.folder / "check.rtk"
        source.write_text(
            """\
import retak.desktop as ui
ui.window("Test", 320, 200)
field = ui.input(10, 10, 180, 40, "Başlık")
ui.set_value(field, "İyi günler")
old = ui.value(field)
ui.set_value(field, "yeni")
assert old == "İyi günler"
assert ui.value(field) == "yeni"
assert ui.frame(60)
n = int(arg(0))
if (n = 1) { ui.frame(0) }
if (n = 2) { ui.value(0) }
if (n = 3) { ui.circle(5, 5, -1, 0) }
if (n = 4) { ui.clear(0x1000000) }
if (n = 5) { ui.value(ui.button(8, 60, 90, 40, "OK")) }
if (n = 6) { ui.window("Other", 100, 100) }
if (n = 7) { ui.rect(0, 0, 10, 10, 6, 0) }
if (n = 8) { ui.button(300, 0, 100, 30, "OK") }
ui.close()
assert not ui.frame(60)
ui.close()
""",
            encoding="utf-8",
        )
        exe = self.folder / "check"
        subprocess.run([sys.executable, ROOT / "retak", "build", source, "-o", exe], check=True)
        for index, reason in enumerate(
            [
                "",
                "kare hızı",
                "numarası",
                "yarıçap",
                "renk",
                "metin alanı",
                "bir pencere",
                "köşe",
                "pencere sınırı",
            ]
        ):
            result = subprocess.run(
                [exe, str(index)], env=ENV, capture_output=True, text=True, timeout=5, check=False
            )
            self.assertEqual(result.returncode, int(bool(reason)), result.stderr)
            self.assertIn(reason, result.stderr)
            self.assertNotIn("Sanitizer", result.stderr)


if __name__ == "__main__":
    unittest.main(verbosity=2)
