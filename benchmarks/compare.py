"""Usage: python3 benchmarks/compare.py path/to/0.5/retak.pyz"""

import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path

root = Path(__file__).resolve().parents[1]
print("| İş | Araç | Derleme (ms) | Çalışma (ms) | En yüksek RSS (KiB) |")
print("|---|---|---:|---:|---:|")
with tempfile.TemporaryDirectory() as directory:
    folder = Path(directory)
    exe = folder / "app"
    mem = folder / "rss"
    for name, n in [("gcd", 1000000), ("squares", 10000000), ("lists", 2000001), ("text", 1000000)]:
        base = root / "benchmarks" / name
        expected = None
        records = {"0.5": [], "0.6": [], "C": []}
        for i in range(5):
            for key in list(records) if i % 2 else reversed(records):
                cmd = ["cc", "-std=c11", "-fstack-protector-strong", "-O3", base.with_suffix(".c")]
                if key != "C":
                    cmd = [
                        sys.executable,
                        sys.argv[1] if key == "0.5" else root / "retak",
                        "build",
                        "-O3",
                        base.with_suffix(".rtk"),
                    ]
                t = time.monotonic()
                subprocess.check_call([*cmd, "-o", exe], stdout=subprocess.DEVNULL)
                mid = time.monotonic()
                out = subprocess.check_output([exe, str(n)])
                end = time.monotonic()
                if expected is None:
                    expected = out
                assert expected == out
                subprocess.check_call(
                    ["/usr/bin/time", "-f", "%M", "-o", mem, exe, str(n)], stdout=subprocess.DEVNULL
                )
                records[key].append(((mid - t) * 1000, (end - mid) * 1000, int(mem.read_text())))
        for key, rows in records.items():
            a, b, c = map(statistics.median, zip(*rows, strict=False))
            print(f"| {name} | {key} | {a:.2f} | {b:.2f} | {c} |")
