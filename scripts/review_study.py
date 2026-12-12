"""Descriptive replay only. No changes to release policy or frozen predictions."""

import argparse
import csv
import json
from collections import Counter, defaultdict
from pathlib import Path

from aihpra.halluscope import audit
from aihpra.replay import replay
from aihpra.selection import combine, language_input, neural_judgment
from scripts.capstone_eval import LABELS, ROOT
from scripts.distinction_study import runtime_case
from scripts.independent_review import cluster_interval


def ratio(n, d):
    return round(n / d, 5) if d else None


def measure(pairs):
    counts = Counter(pairs)
    gold = Counter(a for a, _ in pairs)
    pred = Counter(b for _, b in pairs)
    good = counts["supported", "supported"]
    bad = pred["supported"] - good
    decisions = pred["supported"] + pred["contradicted"]
    f1 = [2 * counts[k, k] / max(1, gold[k] + pred[k]) for k in LABELS]
    return dict(n=len(pairs), retained=good, bad=bad,
                precision=ratio(good, pred["supported"]), recall=ratio(good, gold["supported"]),
                unsupportedAcceptance=ratio(bad, len(pairs) - gold["supported"]),
                macroF1=ratio(sum(f1), len(LABELS)), coverage=ratio(decisions, len(pairs)),
                abstained=len(pairs) - decisions, unavailable=pred["unavailable"])


def calibrate(rows):
    """Confidence in the top class, independent of the production NLI gate."""
    dev = [r for r in rows if r["split"] == "development"]
    test = [r for r in rows if r["split"] == "test"]

    def evaluate(data, cutoff):
        accepted = [r for r in data if cutoff is not None and float(r["score"]) >= cutoff
                    and r["truncated"] == "False" and r["label"] != "neutral"]
        return dict(threshold=cutoff, n=len(data), decided=len(accepted),
                    errors=sum(r["expected"] != r["label"] for r in accepted))

    def reliability(data):
        bins = defaultdict(list)
        squared = 0
        for r in data:
            score = float(r["score"])
            gap = score - (r["label"] == r["expected"])
            squared += gap ** 2
            bins[min(4, int(score * 5))].append(gap)
        return dict(topBrier=ratio(squared, len(data)),
                    ece=ratio(sum(abs(sum(v)) for v in bins.values()), len(data)))

    sweep = [evaluate(dev, t) for t in (.70, .80, .90, .95)]
    selected = next((r["threshold"] for r in sweep if r["decided"] and not r["errors"]), None)
    return dict(development=sweep, selected=selected, test=evaluate(test, selected),
                historicalTest=evaluate(test, .70), devQuality=reliability(dev),
                testQuality=reliability(test))


def intervals(rows, key, metric):
    totals = defaultdict(lambda: [0, 0])
    for r in rows:
        if (r["expected"] == "supported") == (metric == "recall"):
            unit = totals[r[key]]
            unit[0] += r["actual"] == "supported"
            unit[1] += 1
    return dict(clusters=len(totals), bounds=cluster_interval(totals))


def read_csv(path):
    with path.open(newline="") as stream:
        return list(csv.DictReader(stream))


def probe():
    """Keep the text and model fixed. Vary only the CPU session settings."""
    import hashlib
    import numpy as np
    import onnxruntime as ort
    from aihpra.replay import load_model

    record = json.loads((ROOT / "benchmarks/distinction/docker/case-240.json").read_text())
    data = record["input"]
    tokenizer, reference, labels = load_model()
    encoded = tokenizer.encode(data["passages"][0], data["claim"])
    features = dict(input_ids=encoded.ids, attention_mask=encoded.attention_mask,
                    token_type_ids=encoded.type_ids)
    tensors = {x.name: features[x.name] for x in reference.get_inputs()}
    fingerprint = hashlib.sha256(json.dumps(tensors, sort_keys=True).encode()).hexdigest()
    inputs = {key: np.array([v], dtype=np.int64) for key, v in tensors.items()}
    settings = []
    for optimized in (False, True):
        for threads in (1, 2):
            options = ort.SessionOptions()
            options.intra_op_num_threads = threads
            options.inter_op_num_threads = 1
            if not optimized:
                options.graph_optimization_level = ort.GraphOptimizationLevel.ORT_DISABLE_ALL
            session = ort.InferenceSession(str(ROOT / "model/model.onnx"), options,
                                           providers=["CPUExecutionProvider"])
            scores = []
            winners = set()
            for _ in range(5):
                logits = session.run(None, inputs)[0][0]
                weights = np.exp(logits - max(logits))
                winners.add(labels[str(np.argmax(weights))])
                scores.append(round(float(weights.max() / weights.sum()), 6))
            settings.append(dict(threads=threads, optimized=optimized, repeats=len(scores),
                                 labels=sorted(winners), min=min(scores), max=max(scores)))
            del session
    return dict(inputDigest=fingerprint, settings=settings)


def study():
    archive = ROOT / "benchmarks/reviewer"
    cases = json.loads((ROOT / "benchmarks/capstone/claims.json").read_text())
    methods = defaultdict(list)
    for row in read_csv(archive / "judgments.csv"):
        methods[row["method"]].append(row)
    losses = Counter()
    differences = defaultdict(list)
    for i, case in enumerate(cases, 1):
        trace = case["trace"]
        s = audit(trace)
        data = language_input(trace)
        neural = replay(data) if data else None
        for name, output in [("structured", s["judgment"]), ("nli-only", neural_judgment(neural)),
                             ("combined", combine(s, neural))]:
            old = methods[name][i - 1]
            if int(old["id"]) != i or old["expected"] != case["judgment"]:
                raise ValueError("Archive order or labels changed")
            if output != old["actual"]:
                differences[name].append(i)
        if s["judgment"] == "supported" and combine(s, neural) != "supported":
            losses[(case["recipe"], neural["cause"] if neural else "unavailable")] += 1
        for name, disabled in (("minus-context", {"context"}),
                               ("minus-context-and-conflict", {"context", "conflict"})):
            methods[name].append(dict(old, actual=audit(trace, disabled=disabled)["judgment"]))
    if differences.get("structured"):
        raise ValueError("Structured decision drift")
    return dict(source="Frozen judgments plus two exploratory structured ablations",
                scores={name: measure([(r["expected"], r["actual"]) for r in rows])
                        for name, rows in methods.items()},
                intervals={name: {f"{k}-{m}": intervals(methods[name], k, m)
                                  for k in ("group", "recipe") for m in ("recall", "unsafe")}
                           for name in ("structured", "nli-only", "combined")},
                replayDifferences=dict(differences), lostSupports=[
                    dict(recipe=k[0], cause=k[1], count=v) for k, v in sorted(losses.items())],
                confidence=calibrate(read_csv(archive / "language.csv")),
                hostedConfidence=calibrate(read_csv(archive / "github-arm64/language.csv")),
                case240=runtime_case(cases), probe=probe())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    destination = parser.parse_args().output
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(study(), indent=2) + "\n")
