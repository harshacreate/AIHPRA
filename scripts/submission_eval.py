"""Score the predeclared partial-response cases separately from the development replay."""

import argparse
import hashlib
import json
import platform
from pathlib import Path

from aihpra.assess import assess
from aihpra.assurance import RULES, VERIFIER
from aihpra.collect import Capture
from aihpra.halluscope import audit
from scripts.capstone_eval import ROOT, dump, table
from scripts.distinction_study import family_holdout

FRESH_SHA = "9894aa252b8e6635e1e211ffeb4e61f9b47fbcbb135280340cfe2c4a008ed0f5"


def load_design():
    path = ROOT / "benchmarks/submission-v2/fresh-design.json"
    if hashlib.sha256(path.read_bytes()).hexdigest() != FRESH_SHA:
        raise ValueError("Fresh case definitions changed; create a new cohort version.")
    return json.loads(path.read_text())


def replay_response(case):
    origin = case["scheme"] + "://" + case["id"] + ".example"
    capture = Capture(
        origin,
        case["status"],
        [("Content-Type", case["media"]), *case["headers"]],
        case["body"],
        case["complete"],
        0,
        origin + "/",
    )
    return next(
        check
        for check in assess(capture, "sample")["checks"]
        if check["id"] == case["control"]
    )


def evaluate():
    design = load_design()
    rows = []
    for label in design["cases"]:
        case = design["defaults"] | label
        check = replay_response(case)
        obs = check["trace"]["evidence"][0]
        rows.append(
            {
                "id": case["id"],
                "control": case["control"],
                "complete": case["complete"],
                "expectedValue": case["value"],
                "actualValue": obs["value"],
                "expectedJudgment": case["judgment"],
                "actualJudgment": check["audit"]["judgment"],
                "expectedFaults": "|".join(sorted(case["faults"])),
                "actualFaults": "|".join(sorted(check["audit"]["failures"])),
            }
        )
    development = family_holdout()
    return {
        "schema": "submission/2",
        "verifier": VERIFIER,
        "rules": RULES,
        "designSha256": FRESH_SHA,
        "runtime": {
            "platform": platform.platform(),
            "python": platform.python_version(),
        },
        "developmentReplay": {
            "publishedExact": 7,
            "afterFixExact": sum(
                sorted(audit(c["trace"])["failures"]) == sorted(c["faults"])
                for c in development
            ),
            "n": len(development),
        },
        "fresh": {
            "n": len(rows),
            "exact": sum(r["expectedFaults"] == r["actualFaults"] for r in rows),
            "judgmentsCorrect": sum(
                r["expectedJudgment"] == r["actualJudgment"] for r in rows
            ),
            "valuesCorrect": sum(r["expectedValue"] == r["actualValue"] for r in rows),
        },
        "rows": rows,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    output = parser.parse_args().output
    output.mkdir(parents=True, exist_ok=True)
    result = evaluate()
    table(output / "fresh-cases.csv", result.pop("rows"))
    dump(output / "results.json", result)
    print(result["fresh"], result["developmentReplay"])
