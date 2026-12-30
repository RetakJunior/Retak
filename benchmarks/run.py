"""Run comparable whole processes. Compile first, verify output, alternate order."""

import os
import shlex
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
CC = shlex.split(os.environ.get("CC") or "cc")
ROUNDS = 5


def measure(tmp: Path, name: str, n: int):
    c_exe = tmp / "c"
    rtk_exe = tmp / "rtk"
    subprocess.run(
        [*CC, "-std=c11", "-O3", "-fstack-protector-strong", HERE / f"{name}.c", "-o", c_exe],
        check=True,
    )
    subprocess.run(
        [
            sys.executable,
            HERE.parent / "retak",
            "build",
            "-O3",
            HERE / f"{name}.rtk",
            "-o",
            rtk_exe,
        ],
        check=True,
        stdout=subprocess.DEVNULL,
    )
    commands = {
        "C": [c_exe, str(n)],
        "Retak": [rtk_exe, str(n)],
        "Python": [sys.executable, HERE / f"{name}.py", str(n)],
    }
    expected = subprocess.check_output(commands["Python"])
    timings = {key: [] for key in commands}
    for iteration in range(ROUNDS + 1):
        order = list(commands) if iteration % 2 else list(reversed(commands))
        for key in order:
            start = time.perf_counter_ns()
            result = subprocess.check_output(commands[key])
            elapsed = (time.perf_counter_ns() - start) / 1_000_000
            if result != expected:
                raise RuntimeError(f"{name}/{key}: {result!r} != {expected!r}")
            if iteration:
                timings[key].append(elapsed)
    medians = {key: statistics.median(values) for key, values in timings.items()}
    print(f"{name}  n={n}  sonuç={expected.decode().strip()}")
    for key, ms in medians.items():
        print(f"  {key:8} {ms:9.3f} ms   {ms / medians['C']:.2f} × C süresi")


if __name__ == "__main__":
    print(subprocess.check_output([*CC, "--version"], text=True).splitlines()[0])
    print(f"Python {sys.version.split()[0]}, {ROUNDS} ölçümün medyanı")
    with tempfile.TemporaryDirectory() as directory:
        measure(Path(directory), "gcd", 1_000_000)
        measure(Path(directory), "squares", 10_000_000)
        measure(Path(directory), "lists", 2_000_001)
