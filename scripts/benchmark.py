"""Execute the closed, author-labeled pilot on CPU. All metric inputs are bundled."""

import argparse
import hashlib
import json
import math
import os
import platform
import re
import resource
import statistics
import time
from collections import Counter
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from importlib.metadata import version

import numpy as np
from aihpra.halluscope import ROOT, CORPUS, retrieve, audit, classify
from aihpra.replay import replay, REVISION
from aihpra.laboratory import CASES, case
from aihpra.workspace import demo
from aihpra.assurance import snapshot, compare
from scripts.replay_archive import compare_headers, confusion
from aihpra.assess import assess
from aihpra.collect import Capture


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def ratio(n, d):
    return round(n / d, 4) if d else None


def performance(pairs):
    labels = sorted({s for pair in pairs for s in pair})
    grid = {k: {v: 0 for v in labels} for k in labels}
    for a, b in pairs:
        grid[a][b] += 1
    fs = []
    for k in sorted({a for a, _ in pairs}):
        tp = grid[k][k]
        fp = sum(v[k] for label, v in grid.items() if label != k)
        fn = sum(grid[k].values()) - tp
        fs.append(2 * tp / (2 * tp + fp + fn) if 2 * tp + fp + fn else 0)
    return {
        "n": len(pairs),
        "correct": sum(a == b for a, b in pairs),
        "macroF1": round(statistics.mean(fs), 4),
        "confusion": grid,
    }


def nli(p, claim):
    start = time.perf_counter()
    row = replay({"claim": claim, "passages": [p], "citation": 0})["pairs"][0]
    return {**row, "ms": round((time.perf_counter() - start) * 1000, 2)}


def curve(rows, threshold):
    accepted = [
        r
        for r in rows
        if r["label"] != "neutral" and not r["truncated"] and r["score"] >= threshold
    ]
    errors = sum(r["expected"] != r["label"] for r in accepted)
    return {
        "threshold": threshold,
        "accepted": len(accepted),
        "errors": errors,
        "n": len(rows),
        "coverage": ratio(len(accepted), len(rows)),
        "acceptedError": ratio(errors, len(accepted)),
    }


def language(rows):
    return [{"family": f, "expected": y, **nli(p, c)} for f, p, c, y in rows]


def retrieval(queries):
    docs = [d["terms"] + " " + d["passage"] + " " + d["title"] for d in CORPUS]
    tokens = lambda s: Counter(re.findall(r"[a-z0-9]+", s.lower()))
    bags = [tokens(d) for d in docs]
    vocab = sorted(set().union(*bags))
    idf = np.array(
        [math.log(1 + len(docs) / (1 + sum(t in b for b in bags))) for t in vocab]
    )

    def vector(b):
        return np.array([b[t] for t in vocab]) * idf

    m = np.stack([vector(b) for b in bags])
    _, _, v = np.linalg.svd(m, full_matrices=False)
    proj = v[:6].T
    matrix = m @ proj
    rows = []
    for q, gold in queries:
        lexical = [x["id"] for x in retrieve(q, len(CORPUS))]
        query = vector(tokens(q)) @ proj
        scores = (matrix @ query) / (
            np.linalg.norm(matrix, axis=1) * np.linalg.norm(query) + 1e-10
        )
        dense = [CORPUS[i]["id"] for i in np.argsort(-scores)]
        rows.append(
            {
                "expected": gold,
                "bm25": lexical.index(gold) + 1 if gold in lexical else None,
                "lsa": dense.index(gold) + 1,
            }
        )
    return {
        k: {
            "n": len(rows),
            "recallAt1": ratio(sum(r[k] == 1 for r in rows), len(rows)),
            "recallAt3": ratio(sum(0 < (r[k] or 999) <= 3 for r in rows), len(rows)),
            "mrr": round(statistics.mean(1 / r[k] if r[k] else 0 for r in rows), 4),
        }
        for k in ["bm25", "lsa"]
    } | {"cases": rows}


def intervention_metrics():
    runs = []
    pairs = {}
    for name, (_, expected) in CASES.items():
        result = case(name)
        t = result["after"]
        d = result["afterResult"]
        c = t["claim"]
        es = t["evidence"]
        polarity = "present" if c["value"] == "present" else "absent"
        wording = f"The enforcing CSP header is {polarity} on " + (
            "every page." if c["scope"] == "site" else "this response."
        )
        if es:
            n = replay(
                {
                    "claim": wording,
                    "passages": [e["summary"] for e in es],
                    "citation": next(
                        (i for i, e in enumerate(es) if e["id"] == c["citation"]), 0
                    ),
                }
            )
            neural = n["verdict"]
        else:
            neural = "unresolved"
        base = classify(t)
        verdicts = {
            "firstFailure": base == "grounded",
            "structured": d["judgment"] == "supported",
            "nliOnly": neural == "supported",
            "firstFailurePlusNLI": base == "grounded" and neural == "supported",
            "structuredCriticPlusNLI": d["judgment"] == "supported"
            and neural == "supported",
        }
        for key, drop in {
            "withoutScope": {"scope_drift", "stale_context"},
            "withoutCitation": {"citation_drift"},
            "withoutContradiction": {"contradiction", "conflicting_evidence"},
            "withoutCritic": {
                "conflicting_evidence",
                "guidance_only",
                "truncated",
                "stale_context",
            },
        }.items():
            verdicts[key] = not (set(d["failures"]) - drop)
        verdicts["forceDecisions"] = d["judgment"] != "contradicted"
        for k, v in verdicts.items():
            pairs.setdefault(k, []).append(
                (
                    "accept" if expected == "supported" else "withhold",
                    "accept" if v else "withhold",
                )
            )
        runs.append(
            {
                "case": name,
                "expected": expected,
                "actual": d["judgment"],
                "failures": d["failures"],
                "first": base,
                "neural": neural,
            }
        )
    return {
        "judgments": performance([(r["expected"], r["actual"]) for r in runs]),
        "cases": runs,
        "ablation": {k: performance(v) for k, v in pairs.items()},
        "multiFaultDetected": next(r["failures"] for r in runs if r["case"] == "multi"),
    }


def http_stress():
    rows = []
    for name, control, status, media, headers, body, complete, expected in json.loads(
        (ROOT / "benchmarks/pilot/http.json").read_text()
    ):
        cap = Capture(
            "https://fixture.example",
            status,
            [("content-type", media), *headers],
            body,
            complete,
            0,
        )
        check = next(c for c in assess(cap, "sample")["checks"] if c["id"] == control)
        rows.append(
            {
                "id": name,
                "control": control,
                "expected": expected,
                "actual": check["status"],
                "coverage": check["coverage"],
            }
        )
    return {
        "cases": rows,
        "scores": performance([(r["expected"], r["actual"]) for r in rows]),
        "coverage": dict(Counter(r["coverage"] for r in rows)),
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    start = time.perf_counter()
    cpu = time.process_time()
    design = ROOT / "benchmarks/pilot/design.json"
    spec = json.loads(design.read_text())
    calibration = language(spec["calibration"])
    options = [curve(calibration, t) for t in [0.5, 0.6, 0.7, 0.8, 0.9, 0.95, 1.01]]
    valid = [r for r in options if not r["errors"] and r["accepted"]]
    threshold = (
        max(valid, key=lambda r: (r["accepted"], -r["threshold"]))["threshold"]
        if valid
        else 1.01
    )
    held = language(spec["evaluation"])
    hdr = compare_headers()
    measured = intervention_metrics()
    times = [r["ms"] for r in calibration + held]
    samples = {
        stage: snapshot(demo(stage, b"fixture"))
        for stage in ["before", "after", "lost"]
    }
    compares = {
        k: Counter(c["state"] for c in compare(samples[a], samples[b])["changes"])
        for k, a, b in [
            ("repair", "before", "after"),
            ("regression", "after", "before"),
            ("lostRoute", "after", "lost"),
        ]
    }

    def timed(_):
        st = time.perf_counter()
        demo("before", b"fixture")
        return round((time.perf_counter() - st) * 1000, 3)

    with ThreadPoolExecutor(max_workers=2) as pool:
        lat = list(pool.map(timed, range(20)))
    rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / (
        1024**2 if platform.system() == "Darwin" else 1024
    )
    source = list((ROOT / "aihpra").glob("*.py")) + list(
        (ROOT / "scripts").glob("*.py")
    )
    result = {
        "schema": "benchmark/1",
        "dataset": spec["version"],
        "designSha256": digest(design),
        "corpusSha256": digest(ROOT / "research/corpus.json"),
        "sourceSha256": hashlib.sha256(
            "".join(
                str(p.relative_to(ROOT)) + ":" + digest(p) for p in sorted(source)
            ).encode()
        ).hexdigest(),
        "gitCommit": "unavailable (desktop source directory is not a Git checkout)",
        "modelRevision": REVISION,
        "toolVersions": {k: version(k) for k in ["onnxruntime", "numpy", "tokenizers"]},
        "platform": platform.platform(),
        "machine": platform.machine(),
        "python": platform.python_version(),
        "configuration": "local CPU, ONNX thread limits configured in replay.py; no external services",
        "controls": {
            k: confusion([x for x in hdr if x["control"] == k], "actualReview")
            for k in sorted({x["control"] for x in hdr})
        },
        "allHeaders": confusion(hdr, "actualReview"),
        "presenceOnly": confusion(hdr, "presenceReview"),
        "httpStress": http_stress(),
        "headerLeaveOneFamilyOutF1": {
            k: confusion([r for r in hdr if r["control"] != k], "actualReview")["f1"]
            for k in sorted({r["control"] for r in hdr})
        },
        "headerCoverage": {
            "assessed": sum(
                x.get("status", "assessed") not in ("unassessed", "inapplicable")
                for x in hdr
            ),
            "fixtures": len(hdr),
        },
        "verification": measured,
        "retrieval": retrieval(spec["queries"]),
        "language": {
            "calibration": calibration,
            "thresholdSweep": options,
            "selectedThreshold": threshold,
            "evaluation": held,
            "evaluationConfusion": performance(
                [(r["expected"], r["label"]) for r in held]
            ),
            "evaluationAtFrozenThreshold": curve(held, threshold),
            "evaluationAtLegacyThreshold": curve(held, 0.7),
            "riskCoverage": [curve(held, t["threshold"]) for t in options],
        },
        "comparison": compares,
        "performance": {
            "nliMedianMs": statistics.median(times),
            "nliP95Ms": round(float(np.percentile(times, 95)), 2),
            "twoConcurrentFixtureRuns": len(lat),
            "fixtureMedianMs": statistics.median(lat),
            "fixtureP95Ms": round(float(np.percentile(lat, 95)), 2),
            "peakProcessMiB": round(rss, 1),
            "onnxFileBytes": (ROOT / "model/model.onnx").stat().st_size,
            "wallSeconds": round(time.perf_counter() - start, 3),
            "cpuSeconds": round(time.process_time() - cpu, 3),
        },
        "limits": "Author labels, small family clusters; descriptive results. Probability calibration, production timeouts, independently adjudicated natural-language labels, and attached generative-tool attack rates not measured.",
    }
    args.out.write_text(json.dumps(result, indent=2) + "\n")
    print(
        json.dumps({k: result[k] for k in ["allHeaders", "comparison", "performance"]})
    )


if __name__ == "__main__":
    main()
