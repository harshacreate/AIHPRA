"""Generate synthetic, family-grouped evidence-budget cases without network access."""

import argparse
import json
import random
from pathlib import Path

from aihpra.evidence_budget import SOURCES, split_families

SEED = 20261220
REGIMES = ("edge", "service", "legacy")
AVAILABILITY = {
    "edge": (0.88, 0.55, 0.68, 0.96),
    "service": (0.72, 0.90, 0.48, 0.96),
    "legacy": (0.53, 0.62, 0.88, 0.96),
}
ERROR = (0.018, 0.035, 0.055, 0.004)


def generate(seed=SEED, families=30, per_family=40):
    if families < 1 or per_family < 1:
        raise ValueError("Positive family and case counts are required.")
    rows = []
    for family_index in range(families):
        family = f"family-{family_index:03d}"
        regime = REGIMES[family_index % len(REGIMES)]
        rng = random.Random(f"{seed}:{family}")
        for index in range(per_family):
            scope = f"{family}-scope-{index % 4}"
            capture = f"{family}-capture-{index:03d}"
            truth = rng.random() < (0.42 + 0.12 * REGIMES.index(regime))
            claim = rng.random() < 0.5
            shared_outage = rng.random() < 0.10
            shared_error = rng.random() < 0.012
            evidence = {}
            for j, source in enumerate(SOURCES):
                available = rng.random() < AVAILABILITY[regime][j]
                if j < 2 and shared_outage:
                    available = False
                same_scope = rng.random() >= (0.07 if source == "archive" else 0.025)
                fresh = rng.random() >= (0.13 if source == "archive" else 0.025)
                complete = available and rng.random() >= 0.035
                flipped = rng.random() < ERROR[j] or (shared_error and j < 3)
                evidence[source] = {
                    "kind": "observation",
                    "scope": scope if same_scope else "other-scope",
                    "capture": capture if fresh else "previous-capture",
                    "complete": complete,
                    "present": (not truth if flipped else truth) if available else None,
                }
            rows.append({
                "id": f"{family}-{index:03d}", "family": family, "regime": regime,
                "scope": scope, "capture": capture, "claim_present": claim,
                "truth_present": truth, "evidence": evidence,
            })
    return rows


def write_splits(output, seed=SEED, split_seed=17):
    rows = generate(seed)
    parts = split_families(rows, split_seed)
    output.mkdir(parents=True, exist_ok=True)
    for name, part in zip(("train", "validation", "test"), parts):
        with (output / f"{name}.jsonl").open("w", encoding="utf-8") as stream:
            for row in part:
                stream.write(json.dumps(row, sort_keys=True, separators=(",", ":")) + "\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--seed", type=int, default=SEED)
    parser.add_argument("--split-seed", type=int, default=17)
    args = parser.parse_args()
    write_splits(args.output, args.seed, args.split_seed)


if __name__ == "__main__":
    main()
