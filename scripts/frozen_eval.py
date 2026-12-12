"""Run the published edition's code against the original data and model in isolation."""

import argparse
import hashlib
import subprocess
import sys
import tempfile
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
FROZEN_SHA = "86eb5c9bdf6ab2ca048bf3c35eed8731a8cc8271ca082d915521a572bdec3ab6"


def replay(study, destination):
    archive = ROOT / "benchmarks/submission-v2/frozen-evaluator-v1.zip"
    if hashlib.sha256(archive.read_bytes()).hexdigest() != FROZEN_SHA:
        raise ValueError("Published evaluator source digest changed")
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder)
        with ZipFile(archive) as original:
            original.extractall(root)
        for asset in ("benchmarks", "model", "research"):
            (root / asset).symlink_to(ROOT / asset, target_is_directory=True)
        args = ["--output"] if study == "capstone_eval" else []
        subprocess.run(
            [
                sys.executable,
                "-E",
                "-m",
                "scripts." + study,
                *args,
                str(destination.resolve()),
            ],
            cwd=root,
            check=True,
        )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("study", choices=["capstone_eval", "distinction_study"])
    p.add_argument("destination", type=Path)
    a = p.parse_args()
    replay(a.study, a.destination)
