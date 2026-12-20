"""Validate the frozen synthetic benchmark and write its quality summary."""

import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path

from aihpra.evidence_budget import SOURCES, observe, split_families
from experiments.run_evidence_budget import DATA, load_data
from scripts.generate_evidence_budget import SEED, generate


def validate(path):
    parts = load_data(path)
    expected = split_families(generate(SEED), 17)
    if parts != list(expected):
        raise ValueError("Frozen rows do not match the generator and split seed.")
    counts = {}
    for name, rows in zip(("train", "validation", "test"), parts):
        outcomes = {source: Counter() for source in SOURCES}
        for row in rows:
            if type(row["truth_present"]) is not bool or type(row["claim_present"]) is not bool:
                raise ValueError("Labels must be Boolean.")
            if set(row["evidence"]) != set(SOURCES):
                raise ValueError("Unexpected source set.")
            for source in SOURCES:
                outcomes[source][observe(row, source)] += 1
        counts[name] = {
            "rows": len(rows), "families": len({r["family"] for r in rows}),
            "support_labels": sum(r["truth_present"] == r["claim_present"] for r in rows),
            "regimes": dict(Counter(r["regime"] for r in rows)),
            "outcomes": {s: dict(c) for s, c in outcomes.items()},
            "sha256": hashlib.sha256((path / f"{name}.jsonl").read_bytes()).hexdigest(),
        }
    return {"dataset": "AIHPRA Research Benchmark v1.0", "generator_seed": SEED,
            "split_seed": 17, "splits": counts, "quality": "Exact regeneration and disjoint families verified."}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=DATA)
    parser.add_argument("--output", type=Path, default=DATA / "quality.json")
    args = parser.parse_args()
    report = validate(args.data)
    args.output.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print("Validated", sum(s["rows"] for s in report["splits"].values()), "synthetic rows.")


if __name__ == "__main__":
    main()
