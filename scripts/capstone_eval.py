"""Re-run the frozen capstone study and export paired, auditable observations."""

import argparse
import csv
import hashlib
import json
import math
import os
import platform
import random
import resource
import statistics
import subprocess
import sys
import tempfile
import time
from collections import Counter
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from aihpra.assess import assess
from aihpra.assurance import RULES, CORPUS
from scripts import comparison_study
from aihpra.collect import Capture
from aihpra.config_trial import preview, run_trial
from aihpra.halluscope import audit, retrieve
from aihpra.replay import replay, REVISION
from aihpra.selection import language_input, neural_judgment, combine
from importlib.metadata import version

DATA = ROOT / "benchmarks/capstone"
LABELS = [
    "supported",
    "contradicted",
    "insufficient-evidence",
    "out-of-scope",
    "conflicting-evidence",
]
ARCHIVE = "b47093602a11e90a4b529e0ad2672ec8f85c1d91848838e697a262c73ed158bc"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def ratio(n, d):
    return round(n / d, 5) if d else None


def pct(values, p):
    return round(sorted(values)[max(0, math.ceil(len(values) * p) - 1)], 3)


def dump(path, data):
    path.write_text(json.dumps(data, indent=2, allow_nan=False) + "\n")


def table(path, rows):
    with path.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def binary(truth, pred):
    tp = sum(a and b for a, b in zip(truth, pred))
    fp = sum(not a and b for a, b in zip(truth, pred))
    fn = sum(a and not b for a, b in zip(truth, pred))
    tn = len(truth) - tp - fp - fn
    return dict(
        tp=tp,
        fp=fp,
        fn=fn,
        tn=tn,
        precision=ratio(tp, tp + fp),
        recall=ratio(tp, tp + fn),
        f1=ratio(2 * tp, 2 * tp + fp + fn),
    )


def summary(rows):
    classes = {
        k: binary([r["expected"] == k for r in rows], [r["actual"] == k for r in rows])
        for k in LABELS
    }
    counts = Counter((r["expected"], r["actual"]) for r in rows)
    accepted = [r for r in rows if r["actual"] in LABELS[:2]]
    released = [r for r in rows if r["actual"] == "supported"]
    return {
        "n": len(rows),
        "correct": sum(r["actual"] == r["expected"] for r in rows),
        "classes": classes,
        "macroF1": round(statistics.mean(v["f1"] or 0 for v in classes.values()), 5),
        "matrix": {
            k: {p: counts[k, p] for p in LABELS + ["unavailable"]} for k in LABELS
        },
        "accepted": len(accepted),
        "acceptedErrors": sum(r["actual"] != r["expected"] for r in accepted),
        "coverage": ratio(len(accepted), len(rows)),
        "abstentionsOrUnavailable": len(rows) - len(accepted),
        "acceptedRisk": ratio(
            sum(r["actual"] != r["expected"] for r in accepted), len(accepted)
        ),
        "unsupportedAssertionRate": ratio(
            sum(r["expected"] != "supported" for r in released), len(released)
        ),
        "citationErrorRate": ratio(
            sum("citation_drift" in r["expectedFaults"].split("|") for r in released),
            len(released),
        ),
        "released": len(released),
        "unsupportedReleased": sum(r["expected"] != "supported" for r in released),
        "miscitedReleased": sum(
            "citation_drift" in r["expectedFaults"].split("|") for r in released
        ),
    }


def capture_args(row):
    c = row["configuration"]
    origin = c["scheme"] + "://sample.fixture.example"
    return [
        origin,
        c["status"],
        [["Content-Type", c["media"]]] + c.get("headers", []),
        c.get("body", "<title>Fixture</title>"),
        c["complete"],
        0,
        origin + "/",
    ]


def old_predictions(http, traces):
    z = DATA / "baseline-source.zip"
    if sha(z) != ARCHIVE:
        raise ValueError("Historical source digest mismatch")
    with tempfile.TemporaryDirectory() as d:
        with ZipFile(z) as f:
            f.extractall(d)
        code = """import sys,json
sys.path.insert(0,sys.argv[1])
from aihpra.assess import assess
from aihpra.collect import Capture
from aihpra.halluscope import audit
hs,ts=json.load(sys.stdin)
out=[]
for key,args in hs:
 r=next(x for x in assess(Capture(*args))["checks"] if x["id"]==key)
 out.append([r["trace"]["claim"]["value"],r["audit"]["judgment"]])
print(json.dumps([out,[audit(t) for t in ts]]))
"""
        p = subprocess.run(
            [sys.executable, "-I", "-c", code, d],
            input=json.dumps(
                [
                    [(r["group"], capture_args(r)) for r in http],
                    [r["trace"] for r in traces],
                ]
            ),
            text=True,
            cwd=d,
            capture_output=True,
            check=True,
            timeout=150,
        )
    return json.loads(p.stdout)


def release(rows, gate, value):
    eligible = [r for r in rows if r[value] != "unknown"]
    useful = [r for r in eligible if r[value] == r["expected"]]
    released = [r for r in eligible if gate is None or r[gate] == "supported"]
    good = sum(r[value] == r["expected"] for r in released)
    return {
        "candidates": len(rows),
        "eligible": len(eligible),
        "supportedEligible": len(useful),
        "released": len(released),
        "badReleased": len(released) - good,
        "goodReleased": good,
        "releasedError": ratio(len(released) - good, len(released)),
        "usefulRetention": ratio(good, len(useful)),
    }


def language_study():
    design = json.loads((DATA / "language-families.json").read_text())
    rows = []
    for split, family, claim, passages in design["families"]:
        for label, p in zip(("entailment", "contradiction", "neutral"), passages):
            pair = replay(dict(claim=claim, passages=[p], citation=0))["pairs"][0]
            rows.append({"split": split, "group": family, "expected": label, **pair})
    dev = [r for r in rows if r["split"] == "development"]
    held = [r for r in rows if r["split"] == "test"]
    assert {r["group"] for r in dev}.isdisjoint(r["group"] for r in held)

    def score(group, t):
        accepted = [
            r
            for r in group
            if not r["truncated"] and r["score"] >= t and r["label"] != "neutral"
        ]
        errors = sum(r["label"] != r["expected"] for r in accepted)
        return {
            "n": len(group),
            "accepted": len(accepted),
            "errors": errors,
            "risk": ratio(errors, len(accepted)),
        }

    threshold = next(
        (
            t
            for t in (0.70, 0.80, 0.90, 0.95)
            if score(dev, t)["accepted"] and not score(dev, t)["errors"]
        ),
        1.01,
    )
    return {
        "development": score(dev, threshold),
        "selectedThreshold": threshold,
        "heldOut": score(held, threshold),
        "operationalHeldOut": score(held, 0.70),
        "rows": rows,
    }


def deployment_cards():
    import copy

    path = DATA / "application-groups.json"
    if sha(path) != "049954c2a90799a9473070fd4fd19314e097acb4bc8b4e25f502525ff7895828":
        raise ValueError("Application family manifest changed")
    groups = json.loads(path.read_text())["groups"]
    controls = {
        s: {r["group"] for g in groups if g["split"] == s for r in g["routes"]}
        for s in ("development", "test")
    }
    if controls["development"] & controls["test"]:
        raise ValueError("Overlapping application-family controls")
    rows = []
    for g in groups:
        checks = []
        for r in g["routes"]:
            args = capture_args(r)
            args[0] = args[0].replace("sample.fixture", g["id"] + ".fixture")
            args[-1] = args[0] + r["route"]
            report = assess(Capture(*args))
            checks.append(next(c for c in report["checks"] if c["id"] == r["group"]))
        for i, (r, c) in enumerate(zip(g["routes"], checks)):
            t = copy.deepcopy(c["trace"])
            op = r["claimLink"]
            if op == "past-self":
                t["evidence"][0]["capture"] = "prior-capture"
            elif op == "missing-citation":
                t["claim"]["citation"] = "missing"
            elif op == "whole-site":
                t["claim"]["scope"] = "site"
            elif op == "opposite":
                t["claim"]["value"] = (
                    "present" if t["claim"]["value"] == "missing" else "missing"
                )
            elif op == "sibling":
                sibling = checks[1 - i]["trace"]["evidence"][0]
                t["evidence"] = [sibling]
                t["claim"]["citation"] = sibling["id"]
            elif op != "self":
                raise ValueError("Unsupported card operation")
            rows.append(
                {
                    "family": g["id"],
                    "split": g["split"],
                    "route": r["route"],
                    "expected": r["expected"],
                    "actual": c["trace"]["claim"]["value"],
                    "judgment": c["audit"]["judgment"],
                    "linkedExpected": r["referenceJudgment"],
                    "linkedActual": audit(t)["judgment"],
                }
            )
    held = [r for r in rows if r["split"] == "test"]
    return {
        "sha256": sha(path),
        "developmentFamilies": sum(g["split"] == "development" for g in groups),
        "testFamilies": sum(g["split"] == "test" for g in groups),
        "heldOutRows": len(held),
        "responseCorrect": sum(r["expected"] == r["actual"] for r in held),
        "linkChallengeCorrect": sum(
            r["linkedExpected"] == r["linkedActual"] for r in held
        ),
        "ungated": release(held, None, "actual"),
        "structured": release(held, "judgment", "actual"),
        "rows": rows,
    }


def run(out):
    out.mkdir(parents=True, exist_ok=True)
    if (
        sha(DATA / "frozen.json")
        != "8a202a90c149582da639333dddcda7a42ba3848bcc314623c4ba3f9aff9db609"
    ):
        raise ValueError("Unrecognized frozen protocol")
    manifest = json.loads((DATA / "frozen.json").read_text())
    for k, v in manifest.items():
        if sha(DATA / k) != v:
            raise ValueError("Frozen input changed: " + k)
    if (
        sha(DATA / "language-families.json")
        != (DATA / "language.sha256").read_text().strip()
    ):
        raise ValueError("Language family manifest changed")
    hs = json.loads((DATA / "responses.json").read_text())
    ts = json.loads((DATA / "claims.json").read_text())
    old_http, old_claim = old_predictions(hs, ts)
    http = []
    timings = []
    for r, (old, old_j) in zip(hs, old_http):
        start = time.perf_counter()
        report = assess(Capture(*capture_args(r)))
        timings.append((time.perf_counter() - start) * 1000)
        c = next(c for c in report["checks"] if c["id"] == r["group"])
        http.append(
            {
                "id": r["id"],
                "control": r["group"],
                "expected": r["expected"],
                "actual": c["trace"]["claim"]["value"],
                "coverage": c["coverage"],
                "judgment": c["audit"]["judgment"],
                "old": old,
                "oldJudgment": old_j,
                "retrieved": int(r["group"] in c["trace"]["retrieved"]),
            }
        )
    allrows = []
    scores = {}
    cache = {}
    nli_times = []
    counts = Counter()
    exact = 0
    tags = {}
    for idx, r in enumerate(ts):
        t = r["trace"]
        data = language_input(t)
        neural = None
        if data:
            key = json.dumps(data, sort_keys=True)
            if key not in cache:
                start = time.perf_counter()
                cache[key] = replay(data)
                nli_times.append((time.perf_counter() - start) * 1000)
            neural = cache[key]
        s = audit(t)
        faults = set(s["failures"])
        expect = set(r["faults"])
        exact += faults == expect
        for f in expect | faults:
            tags.setdefault(f, [])
            counts[(f, f in expect, f in faults)] += 1
        val = t["evidence"][0]["value"] if t["evidence"] else "unknown"
        value_j = (
            "insufficient-evidence"
            if val == "unknown"
            else "supported"
            if val == t["claim"]["value"]
            else "contradicted"
        )
        matches = [e for e in t["evidence"] if e["id"] == t["claim"]["citation"]]
        citation_ok = (
            len(matches) == 1 and matches[0]["control"] == t["claim"]["control"]
        )
        methods = {
            "citation-match": "supported" if citation_ok else "insufficient-evidence",
            "without-scope-context": audit(t, disabled={"scope", "context"})[
                "judgment"
            ],
            "starting-release": old_claim[idx]["judgment"],
            "value-only": value_j,
            "structured": s["judgment"],
            "nli-only": neural_judgment(neural),
            "combined": combine(s, neural),
            "without-abstention": s["judgment"]
            if s["judgment"] in LABELS[:2]
            else ("supported" if val == t["claim"]["value"] else "contradicted"),
        }
        for off in ("scope", "citation", "conflict", "critic"):
            methods["without-" + off] = audit(t, disabled={off})["judgment"]
        for name, actual in methods.items():
            allrows.append(
                {
                    "id": idx + 1,
                    "group": r["group"],
                    "recipe": r["recipe"],
                    "referenceValue": t["claim"]["value"],
                    "method": name,
                    "expected": r["judgment"],
                    "actual": actual,
                    "expectedFaults": "|".join(sorted(expect)),
                    "structuredFaults": "|".join(sorted(faults)),
                }
            )
    groups = sorted({r["control"] for r in http})
    for name in methods:
        scored = [r for r in allrows if r["method"] == name]
        scores[name] = summary(scored)
        grouped = {
            g: [r["actual"] == r["expected"] for r in scored if r["group"] == g]
            for g in groups
        }
        rng = random.Random(246)
        draws = [
            statistics.mean(
                v
                for group in rng.choices(groups, k=len(groups))
                for v in grouped[group]
            )
            for _ in range(500)
        ]
        scores[name]["controlClusterAccuracy95"] = [
            pct(draws, 0.025),
            pct(draws, 0.975),
        ]
        scores[name]["evaluable"] = sum(r["actual"] != "unavailable" for r in scored)
        common = [r for r in scored if language_input(ts[r["id"] - 1]["trace"])]
        scores[name]["commonNliSubset"] = summary(common)
    attrib = {}
    for tag in tags:
        a, b, c = (
            counts[tag, True, True],
            counts[tag, False, True],
            counts[tag, True, False],
        )
        attrib[tag] = {
            "tp": a,
            "fp": b,
            "fn": c,
            "precision": ratio(a, a + b),
            "recall": ratio(a, a + c),
            "f1": ratio(2 * a, 2 * a + b + c),
        }
    controls = {}
    for g in groups:
        rows = [r for r in http if r["control"] == g]
        controls[g] = binary(
            [r["expected"] == "missing" for r in rows],
            [r["actual"] == "missing" for r in rows],
        ) | {
            "n": len(rows),
            "expectedDeterminate": sum(r["expected"] != "unknown" for r in rows),
            "coverage": dict(Counter(r["coverage"] for r in rows)),
        }
    current = release(http, None, "actual")
    gated = release(http, "judgment", "actual")
    perf = {
        "firstHttpMs": round(timings[0], 3),
        "warmHttpN": len(timings) - 1,
        "warmHttpP50Ms": pct(timings[1:], 0.5),
        "warmHttpP95Ms": pct(timings[1:], 0.95),
        "httpPerSecond": round(1000 / statistics.mean(timings[1:]), 2),
        "coldNliMs": round(nli_times[0], 3),
        "uniqueNliInputs": len(cache),
        "warmNliP50Ms": pct(nli_times[1:], 0.5),
        "warmNliP95Ms": pct(nli_times[1:], 0.95),
        "completedResponses": len(http),
        "executionFailures": 0,
    }
    trial = run_trial(preview()["digest"])
    lang = language_study()
    perf["peakProcessMiB"] = round(
        resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        / (1048576 if sys.platform == "darwin" else 1024),
        2,
    )
    source = hashlib.sha256()
    for p in sorted((ROOT / "aihpra").glob("*.py")) + [
        Path(__file__),
        Path(comparison_study.__file__),
    ]:
        source.update(p.name.encode() + b"\0" + p.read_bytes())
    results = {
        "schema": "capstone-results/2",
        "comparisonStudy": comparison_study.evaluate(),
        "sourceSha256": source.hexdigest(),
        "startingSubsetSha256": ARCHIVE,
        "dataset": manifest,
        "languageSha256": sha(DATA / "language-families.json"),
        "corpusVersion": CORPUS,
        "corpusSha256": sha(ROOT / "research/corpus.json"),
        "rules": RULES,
        "modelRevision": REVISION,
        "modelSha256": sha(ROOT / "model/model.onnx"),
        "host": {
            "platform": platform.platform(),
            "machine": platform.machine(),
            "python": platform.python_version(),
            "onnxruntime": version("onnxruntime"),
            "cpus": os.cpu_count(),
        },
        "seed": 246,
        "responses": {
            "n": len(http),
            "correct": sum(r["actual"] == r["expected"] for r in http),
            "oldCorrect": sum(r["old"] == r["expected"] for r in http),
            "controls": controls,
            "recallAt3": ratio(sum(r["retrieved"] for r in http), len(http)),
        },
        "release": {
            "startingRelease": release(http, "oldJudgment", "old"),
            "ungated": current,
            "structured": gated,
            "targetMet": gated["releasedError"] < current["releasedError"]
            and gated["usefulRetention"] >= 0.8,
        },
        "claims": scores,
        "attribution": {
            "n": len(ts),
            "exact": exact,
            "oldExact": sum(
                set(x["failures"]) == set(r["faults"]) for x, r in zip(old_claim, ts)
            ),
            "labels": attrib,
        },
        "freeText": lang,
        "deploymentCards": deployment_cards(),
        "fixture": {
            "requests": trial["requests"],
            "routes": [
                {"route": r["route"], "state": r["change"]} for r in trial["routes"]
            ],
        },
        "performance": perf,
    }
    table(out / "application-groups.csv", results["deploymentCards"]["rows"])
    table(out / "comparison-cases.csv", results["comparisonStudy"]["rows"])
    table(out / "responses.csv", http)
    table(out / "judgments.csv", allrows)
    table(out / "language.csv", lang["rows"])
    errors = [
        r
        for r in allrows
        if r["actual"] != r["expected"]
        and r["method"] in ("structured", "nli-only", "combined", "starting-release")
    ]
    table(out / "errors.csv", errors)
    dump(out / "results.json", results)
    display = [(k, scores[k]["macroF1"]) for k in scores]
    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="780" height="490" viewBox="0 0 780 490"><title>Five-class verification macro-F1, 324 structured challenge records</title><rect width="780" height="490" fill="white"/><g font-family="sans-serif" fill="#172238"><text x="18" y="32" font-size="21">Five-class verification on the structured challenge</text>'
    ]
    for i, (k, v) in enumerate(display):
        y = 65 + 31 * i
        svg.append(
            f'<text x="18" y="{y}">{k}</text><rect x="201" y="{y - 13}" width="{v * 435:.2f}" height="15" fill="#23569a"/><text x="650" y="{y}">{v:.3f}</text>'
        )
    svg.append(
        '<text x="18" y="465">324 rows · 9 related control families · macro-F1 ranges from 0 to 1</text></g></svg>'
    )
    (out / "verification.svg").write_text("".join(svg))
    chart = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="760" height="250"><title>Release decisions on unmodified report candidates</title><rect width="760" height="250" fill="white"/><g font-family="sans-serif" fill="#172238"><text x="18" y="30" font-size="21">Release decisions on unmodified report candidates</text>'
    ]
    for i, (name, res) in enumerate(results["release"].items()):
        if not isinstance(res, dict):
            continue
        y = 70 + i * 47
        chart.extend(
            [
                f'<text x="18" y="{y + 12}">{name}</text>',
                f'<rect x="170" y="{y}" width="{res["goodReleased"] * 5}" height="15" fill="#19705c"/>',
                f'<rect x="{170 + res["goodReleased"] * 5}" y="{y}" width="{res["badReleased"] * 5}" height="15" fill="#b74825"/>',
                f'<text x="510" y="{y + 12}">{res["goodReleased"]} supported · {res["badReleased"]} unsupported</text>',
            ]
        )
    chart.append(
        '<text x="18" y="228">One designated claim per response. Unknown-value candidates are withheld.</text></g></svg>'
    )
    (out / "release.svg").write_text("".join(chart))
    lines = [
        "# Capstone results",
        "",
        f"{results['responses']['correct']}/{len(http)} designated response values matched the authored configuration labels. The original release matched {results['responses']['oldCorrect']}/{len(http)}.",
        "",
        f"Ungated and gated report errors were {current['badReleased']}/{current['released']} and {gated['badReleased']}/{gated['released']}. Supported retention was {gated['goodReleased']}/{gated['supportedEligible']}. Strict error reduction target met: {results['release']['targetMet']}.",
        "",
        "| Method | Correct / 324 | Macro-F1 | Decisive judgments | Errors among decisive |",
        "|---|---:|---:|---:|---:|",
    ]
    lines.extend(
        f"| {k} | {v['correct']} | {v['macroF1']:.3f} | {v['accepted']} | {v['acceptedErrors']} |"
        for k, v in scores.items()
    )
    lines += [
        "",
        f"Exact fault-set agreement: {exact}/{len(ts)}. Original release: {results['attribution']['oldExact']}/{len(ts)}.",
        "",
        f"Grouped language holdout: {lang['heldOut']['errors']} errors among {lang['heldOut']['accepted']} accepted of {lang['heldOut']['n']} cases, threshold {lang['selectedThreshold']}.",
        "",
        f"At the operational 0.70 cutoff, free-text replay made {lang['operationalHeldOut']['errors']} errors among {lang['operationalHeldOut']['accepted']} accepted cases. At the development-selected abstain-all fallback, accepted-case risk is undefined.",
        "",
        f"Four held-out application families gave {results['deploymentCards']['responseCorrect']}/8 matching response values and {results['deploymentCards']['linkChallengeCorrect']}/8 matching designated evidence-link judgments. See application-groups.csv for each case.",
        "",
        f"Warm assessment p50/p95: {perf['warmHttpP50Ms']}/{perf['warmHttpP95Ms']} ms over {perf['warmHttpN']} responses. Per-process peak RSS: {perf['peakProcessMiB']} MiB.",
        "",
        "See results.json for confusion matrices, per-control metrics, calibration, counts and control-cluster intervals. An undefined ratio is null. Macro-F1 counts absent predictions as zero. Unscorable NLI cases remain unavailable in the full-suite denominator. Common-input scores are reported separately. Each warm NLI timing is a unique rendered input. Errors.csv lists every failed structured, historical, neural and combined challenge prediction.",
        "",
        "Synthetic scenario and wording families are correlated. Eligible release comparisons exclude undetermined candidate claims. Evidence and claim may share the same incorrect parse. The data do not establish error reduction on deployed applications.",
    ]
    comp = results["comparisonStudy"]
    lines.extend(
        [
            "",
            f"Comparator regression cohort: {comp['matched']}/{comp['cases']} expected transitions. False improvements: {comp['incorrectImprovements']}/{comp['cases'] - comp['expectedImprovements']} cases with no expected improvement.",
            "",
            "| Challenge method | Unsupported accepted / unsupported tested | Supported retained / supported tested | Abstained / scorable |",
            "|---|---:|---:|---:|",
        ]
    )
    for name, v in scores.items():
        s = v["classes"]["supported"]
        lines.append(
            f"| {name} | {s['fp']}/{s['fp'] + s['tn']} | {s['tp']}/{s['tp'] + s['fn']} | {v['evaluable'] - v['accepted']}/{v['evaluable']} |"
        )
    lines.extend(
        [
            "",
            "The citation-match baseline releases if exactly one cited record has the claimed control. It ignores value, scope, completeness and observation kind. The joint ablation disables direct scope and capture checks while retaining the comparable-evidence critic. Unavailable NLI input remains in the release denominator and is excluded from the scorable abstention denominator.",
        ]
    )
    (out / "RESULTS.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines[2:5]))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=ROOT / "benchmark-runs/latest")
    run(parser.parse_args().output)
