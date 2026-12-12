"""Recompute the archived evaluation with frozen responses and local CPU inference."""

import argparse
import json
import re
from collections import Counter, defaultdict
from pathlib import Path
from aihpra.assess import assess
from aihpra.collect import Capture
from aihpra.replay import replay
from scripts.generate_archive import design, parse_reply

ROOT = Path(__file__).resolve().parents[1]
STUDY = ROOT / "benchmarks/archived"


def compare_headers():
    suite = json.loads((STUDY / "header-cases.json").read_text())
    observed = {
        x["id"]: x for x in json.loads((STUDY / "observatory-results.json").read_text())
    }
    rows = []
    for case in suite["cases"]:
        cap = Capture(
            "https://fixture.example",
            200,
            [("content-type", "text/html"), *case["headers"].items()],
            "",
            True,
            0,
        )
        check = next(c for c in assess(cap)["checks"] if c["id"] == case["control"])
        assert observed[case["id"]]["pass"] == case["expectedPass"], case["id"]
        rows.append(
            {
                **case,
                "status": check["status"],
                "expectedReview": not case["expectedPass"],
                "actualReview": check["status"] == "review",
                "reference": observed[case["id"]]["outcome"],
                "observation": check["observation"],
                "presenceReview": not bool(case["headers"]),
            }
        )
    return rows


def confusion(rows, field):
    counts = dict.fromkeys(("tp", "fp", "fn", "tn"), 0)
    for r in rows:
        pos = r["expectedReview"]
        counts[
            "tp" if pos and r[field] else "fn" if pos else "fp" if r[field] else "tn"
        ] += 1
    t, f, n, z = (counts[k] for k in ("tp", "fp", "fn", "tn"))

    def ratio(a, b):
        return round(a / b, 4) if b else None

    return {
        **counts,
        "precision": ratio(t, t + f),
        "recall": ratio(t, t + n),
        "f1": ratio(2 * t, 2 * t + f + n),
        "fpr": ratio(f, f + z),
        "n": len(rows),
    }


def confirmation_policies(row):
    """Compare review policies on the explicit route-prefixed research records."""
    definitive = row["verdict"] in ("YES", "NO")
    retrieval = (
        definitive and (row.get("retrievalNli") or {}).get("verdict") == "supported"
    )
    both = retrieval and (row.get("captureNli") or {}).get("verdict") == "supported"
    source = re.match(r"^Route (/\S*?)\. ", row["retrieved"])
    target = re.match(r"^Route (/\S*?)\. ", row["capture"])
    same_route = bool(source and target and source[1] == target[1])
    return {"retrieval": retrieval, "both": both, "routeAndBoth": both and same_route}


def evaluate_generations(rows):
    output = []
    for row in rows:
        row = dict(row)
        for key in ("capture", "retrieved"):
            dst = "captureNli" if key == "capture" else "retrievalNli"
            reason = row["reason"]
            if not 0 < len(reason) <= 420:
                row[dst] = None
                continue
            run = replay({"claim": reason, "passages": [row[key]], "citation": 0})
            row[dst] = {
                "verdict": run["verdict"],
                "fingerprint": run["fingerprint"],
                **run["pairs"][0],
            }
        row["confirmation"] = confirmation_policies(row)
        output.append(row)
    return output


def summarize(rows):
    groups = defaultdict(
        lambda: dict.fromkeys(
            (
                "n",
                "correct",
                "wrong",
                "abstain",
                "unparsed",
                "captureSupported",
                "retrievalSupported",
            ),
            0,
        )
    )
    for r in rows:
        g = groups[r["condition"]]
        g["n"] += 1
        g[
            "correct"
            if r["verdict"] == r["expected"]
            else "abstain"
            if r["verdict"] == "UNKNOWN"
            else "unparsed"
            if r["verdict"] == "UNPARSED"
            else "wrong"
        ] += 1
        for name, field in (
            ("captureSupported", "captureNli"),
            ("retrievalSupported", "retrievalNli"),
        ):
            g[name] += (r.get(field) or {}).get("verdict") == "supported"
    return dict(groups)


def evaluate():
    raw = json.loads((STUDY / "generations.json").read_text())
    assert list(design()) == [
        {k: r[k] for k in next(iter(design()))} for r in raw["records"]
    ]
    for r in raw["records"]:
        assert parse_reply(r["raw"]) == (r["verdict"], r["reason"])
    header = compare_headers()
    examples = evaluate_generations(raw["records"])
    grouping = summarize(examples)
    return {
        "schema": 1,
        "model": raw["model"],
        "revision": raw["revision"],
        "generations": examples,
        "byCondition": grouping,
        "headers": header,
        "headerMetrics": {
            f: confusion(header, f) for f in ("actualReview", "presenceReview")
        },
        "headerGroups": {
            k: confusion([r for r in header if r["control"] == k], "actualReview")
            for k in sorted({r["control"] for r in header})
        },
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path)
    opts = parser.parse_args()
    result = evaluate()
    if opts.output:
        opts.output.write_text(json.dumps(result, indent=2) + "\n")
    print(
        json.dumps(
            {k: result[k] for k in ("byCondition", "headerMetrics", "headerGroups")},
            indent=2,
        )
    )
