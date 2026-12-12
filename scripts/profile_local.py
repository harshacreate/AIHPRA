"""Measure serial, warmed local calls. No targets, network requests or user data."""
import argparse
import json
import math
import os
import platform
import resource
import statistics
import subprocess
import sys
import time
from importlib.metadata import version
from pathlib import Path

from aihpra.assess import assess, demo_capture
from aihpra.halluscope import retrieve
from aihpra.replay import replay
from aihpra.selection import language_input


def sample(call, n):
    for _ in range(5):
        call()
    times = []
    cpu = time.process_time()
    start = time.perf_counter()
    for _ in range(n):
        t = time.perf_counter_ns()
        call()
        times.append(time.perf_counter_ns() - t)
    wall = time.perf_counter() - start
    cpu = time.process_time() - cpu
    times.sort()
    return {
        "n": n, "medianMs": round(statistics.median(times)/1e6, 5),
        "p95Ms": round(times[math.ceil(n*.95)-1]/1e6, 5),
        "p99Ms": round(times[math.ceil(n*.99)-1]/1e6, 5),
        "callsPerSecond": round(n/wall, 2), "percentOfOneCPU": round(100*cpu/wall, 2),
        "processPeakMiB": round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss /
            (1048576 if sys.platform == "darwin" else 1024), 2),
    }


def profile():
    cap = demo_capture()
    rows = json.loads(Path("benchmarks/capstone/claims.json").read_text())
    pair = language_input(rows[239]["trace"])
    cpu = platform.processor()
    if sys.platform == "darwin":
        cpu = subprocess.check_output(["sysctl","-n","machdep.cpu.brand_string"],text=True).strip()
    return {
        "os": platform.platform(), "cpu": cpu, "logicalCores": os.cpu_count(),
        "python": platform.python_version(),
        "versions": {p: version(p) for p in ("numpy","tokenizers","onnxruntime")},
        "lookup": sample(lambda: retrieve("content security policy"), 3000),
        "atlas": sample(lambda: assess(cap, "sample", route_secret=b"timing"), 500),
        "case240": sample(lambda: replay(pair), 120),
    }


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("output", type=Path)
    path = p.parse_args().output
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(profile(), indent=2)+"\n")
