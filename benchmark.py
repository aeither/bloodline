"""Measure the standalone Blood process on a pre-extracted Git log."""

import statistics
import subprocess
import tempfile
import time
from pathlib import Path

from history import extract


def measure(binary, log):
    def run():
        return subprocess.check_output([binary], input=log)

    result = run()
    elapsed = []
    for _ in range(25):
        start = time.perf_counter_ns()
        output = run()
        elapsed.append((time.perf_counter_ns() - start) / 1e6)
        if output != result:
            raise RuntimeError("Engine output changed between runs")
    size = binary.stat().st_size
    median = statistics.median(elapsed)
    print(
        f"{size:,} bytes | {median:.1f} ms median (25 runs) | "
        f"{len(log):,} input bytes | {len(result):,} output bytes"
    )
    return result, (size, median)


if __name__ == "__main__":
    import sys

    with tempfile.TemporaryDirectory() as tmp:
        engine = Path(tmp) / "engine"
        subprocess.run(
            ["blood", "build", "--release", "-o", engine],
            cwd=Path(__file__).resolve().parent / "city",
            check=True,
        )
        measure(engine, extract(sys.argv[1]))
