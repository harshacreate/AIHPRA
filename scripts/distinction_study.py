"""Replay predeclared response transitions and matched challenge methods offline."""

import argparse
import copy
import json
import platform
from collections import Counter
from importlib.metadata import version
from pathlib import Path

from aihpra.assess import assess
from aihpra.assurance import compare, snapshot
from aihpra.collect import Capture
from aihpra.halluscope import audit
from aihpra.replay import REVISION, load_model, replay
from aihpra.selection import combine, language_input, neural_judgment
from scripts.capstone_eval import DATA, ROOT, capture_args, dump, sha, table
from scripts.independent_review import metrics, predictions

DESIGN = ROOT / "benchmarks/distinction/transitions-design.json"
DESIGN_SHA = "528d5b9bb9dec5b6a8544de0bef26aa0a8cd93c60165bf2f4a1a9b03c4cdd517"


def measured(c):
    origin = c["scheme"] + "://" + c["host"]
    response = Capture(
        origin,
        c["status"],
        [("Content-Type", c["media"]), *c["headers"]],
        c["body"],
        c["complete"],
        0,
        origin + c["path"],
    )
    return snapshot(assess(response, "sample", route_secret=b"public transition study"))


def transitions():
    if sha(DESIGN) != DESIGN_SHA:
        raise ValueError(
            "Transition design changed. Version the cohort before scoring."
        )
    design = json.loads(DESIGN.read_text())
    rows = []
    for case in design["cases"]:
        ctrl = case["control"]
        variant = design["controls"][ctrl]
        before = measured(design["defaults"] | variant[case["before"]])
        after = measured(
            design["defaults"] | variant[case["after"]] | case["afterContext"]
        )
        diff = compare(before, after)
        record = next(r for r in diff["changes"] if r["control"] == ctrl)
        rows.append(
            {k: case[k] for k in ("id", "control", "underlying", "expected")}
            | {
                "actual": record["state"],
                "before": record["before"]["status"],
                "after": record["after"]["status"],
                "beforeCoverage": record["before"]["coverage"],
                "afterCoverage": record["after"]["coverage"],
                "reasons": "|".join(diff["reasons"]),
            }
        )
    return rows


def runtime_case(cases):
    trace = cases[239]["trace"]
    data = language_input(trace)
    result = replay(data)
    structured = audit(trace)
    return {
        "id": 240,
        "platform": platform.platform(),
        "machine": platform.machine(),
        "python": platform.python_version(),
        "onnxruntime": version("onnxruntime"),
        "tokenizers": version("tokenizers"),
        "numpy": version("numpy"),
        "providers": load_model()[1].get_providers(),
        "modelRevision": REVISION,
        "modelSha256": sha(ROOT / "model/model.onnx"),
        "reference": cases[239]["judgment"],
        "input": data,
        "pair": result["pairs"][0],
        "threshold": result["threshold"],
        "neural": neural_judgment(result),
        "structured": structured["judgment"],
        "faults": structured["failures"],
        "combined": combine(structured, result),
        "combinedReleased": combine(structured, result) == "supported",
    }


def family_holdout():
    source = DATA / "application-groups.json"
    if (
        sha(source)
        != "049954c2a90799a9473070fd4fd19314e097acb4bc8b4e25f502525ff7895828"
    ):
        raise ValueError("Frozen application families changed")
    annotation = DESIGN.with_name("family-faults.json")
    if (
        sha(annotation)
        != "abec3d1904c59dc8f4a59cd4a05edb51059c843ae987114d2d66ad4370056360"
    ):
        raise ValueError("Supplementary reference changed")
    faults = json.loads(annotation.read_text())["cases"]
    cases = []
    for family in json.loads(source.read_text())["groups"]:
        if family["split"] != "test":
            continue
        traces = []
        for card in family["routes"]:
            args = capture_args(card)
            args[0] = args[0].replace("sample.fixture", family["id"] + ".fixture")
            args[-1] = args[0] + card["route"]
            report = assess(Capture(*args))
            traces.append(
                next(x["trace"] for x in report["checks"] if x["id"] == card["group"])
            )
        for idx, card in enumerate(family["routes"]):
            trace = copy.deepcopy(traces[idx])
            op = card["claimLink"]
            if op == "sibling":
                observation = traces[1 - idx]["evidence"][0]
                trace["evidence"] = [observation]
                trace["claim"]["citation"] = observation["id"]
            elif op == "whole-site":
                trace["claim"]["scope"] = "site"
            elif op == "opposite":
                trace["claim"]["value"] = (
                    "present" if trace["claim"]["value"] == "missing" else "missing"
                )
            elif op != "self":
                raise ValueError("Unrecognized held-out intervention: " + op)
            cid = family["id"] + card["route"]
            cases.append(
                {
                    "id": cid,
                    "group": card["group"],
                    "trace": trace,
                    "recipe": op,
                    "judgment": card["referenceJudgment"],
                    "faults": faults[cid],
                }
            )
    if {c["id"] for c in cases} != set(faults):
        raise ValueError("Unpaired held-out reference")
    return cases


def paired_table(cases, path):
    paired = []
    for idx, (case, pred) in enumerate(zip(cases, predictions(cases)), 1):
        for method, (judgment, faults) in pred.items():
            paired.append(
                {
                    "id": case.get("id", idx),
                    "control": case["group"],
                    "recipe": case["recipe"],
                    "method": method,
                    "gold": case["judgment"],
                    "release": "release"
                    if case["judgment"] == "supported"
                    else "withhold",
                    "judgment": judgment,
                    "faults": faults,
                    "goldFaults": sorted(case["faults"]),
                }
            )
    table(
        path,
        [
            {
                **r,
                "faults": "not emitted"
                if r["faults"] is None
                else "|".join(r["faults"]),
                "goldFaults": "|".join(r["goldFaults"]),
            }
            for r in paired
        ],
    )
    return {m: metrics([r for r in paired if r["method"] == m]) for m in sorted(pred)}


def run(path, probe_only=False):
    path.mkdir(parents=True, exist_ok=True)
    cases = json.loads((DATA / "claims.json").read_text())
    dump(path / "case-240.json", runtime_case(cases))
    if probe_only:
        return
    transitions_report = transitions()
    table(path / "transitions.csv", transitions_report)
    methods = paired_table(cases, path / "paired.csv")
    held = paired_table(family_holdout(), path / "family-holdout.csv")
    missed = [
        r["id"]
        for r in transitions_report
        if r["underlying"] == "repair" and r["actual"] != "improved"
    ]
    false = [
        r["id"]
        for r in transitions_report
        if r["underlying"] != "repair" and r["actual"] == "improved"
    ]
    totals = {
        "cases": len(transitions_report),
        "matches": sum(r["expected"] == r["actual"] for r in transitions_report),
        "repairs": sum(r["underlying"] == "repair" for r in transitions_report),
        "missedRepairs": missed,
        "eligibleRepairs": sum(r["expected"] == "improved" for r in transitions_report),
        "missedEligibleRepairs": [
            r["id"]
            for r in transitions_report
            if r["expected"] == "improved" and r["actual"] != "improved"
        ],
        "nonRepairs": sum(r["underlying"] != "repair" for r in transitions_report),
        "falseImprovements": false,
        "states": dict(Counter(r["actual"] for r in transitions_report)),
    }
    dump(
        path / "summary.json",
        {
            "schema": "distinction/1",
            "designSha256": DESIGN_SHA,
            "challengeSha256": sha(DATA / "claims.json"),
            "transitions": totals,
            "challenge": methods,
            "syntheticFamilyHoldout": held,
            "heldOutField": {"status": "awaiting enrollment", "apps": 0, "cases": 0},
        },
    )
    print(
        f"{totals['matches']}/{totals['cases']} policy labels; missed physical repairs {missed}; false improvements {false}"
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("output", type=Path)
    p.add_argument("--probe-only", action="store_true")
    a = p.parse_args()
    run(a.output, a.probe_only)
