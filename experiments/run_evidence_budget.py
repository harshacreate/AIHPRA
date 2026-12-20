"""Evaluate frozen synthetic evidence-budget policies on held-out families."""

import argparse
import itertools
import json
import platform
import random
import statistics
import time
import tracemalloc
from collections import Counter, defaultdict
from pathlib import Path

from aihpra.evidence_budget import (
    ABSTAIN_COST, COSTS, QUERY_COST, SOURCES, WRONG_COST, BudgetPolicy, CategoricalNaiveBayes,
    observe, run_fixed, split_families,
)

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "datasets/aihpra-research-v1.0"
OUTPUT = ROOT / "benchmarks/evidence-budget-v1"
SEEDS = (17, 29, 43, 71, 101)


def load_data(path):
    parts = []
    for name in ("train", "validation", "test"):
        with (path / f"{name}.jsonl").open(encoding="utf-8") as stream:
            parts.append([json.loads(line) for line in stream if line.strip()])
    ids = [r["id"] for part in parts for r in part]
    families = [{r["family"] for r in part} for part in parts]
    if len(ids) != len(set(ids)) or any(
        families[i] & families[j] for i in range(3) for j in range(i)
    ):
        raise ValueError("Duplicate IDs or overlapping family splits.")
    return parts


def run_case(case, policy, kind, order, budget):
    def query(source):
        return observe(case, source)
    if kind in ("adaptive", "naive_bayes"):
        result = policy.run(case["regime"], query)
    elif kind == "consensus":
        trace = [(source, query(source)) for source in SOURCES]
        signs = {v for _, v in trace} & {"+", "-"}
        decision = ("support" if "+" in signs else "refute") if len(signs) == 1 else "abstain"
        result = {"decision": decision, "trace": trace, "cost": sum(COSTS.values())}
    else:
        result = run_fixed(query, budget, order)
    truth = case["truth_present"] == case["claim_present"]
    return {
        "id": case["id"], "family": case["family"], "truth": truth,
        **result, "score": policy.score(case["regime"], result["trace"]),
    }


def loss(row):
    decision = row["decision"]
    error = decision != "abstain" and (decision == "support") != row["truth"]
    return WRONG_COST * error + ABSTAIN_COST * (decision == "abstain") + QUERY_COST * row["cost"]


def best_order(training, policy, budget):
    return min(
        itertools.permutations(SOURCES),
        key=lambda order: sum(loss(run_case(r, policy, "fixed", order, budget)) for r in training),
    )


def ranking_metrics(rows):
    positives = sum(r["truth"] for r in rows)
    negatives = len(rows) - positives
    if not positives or not negatives:
        return None, None
    by_score = defaultdict(lambda: [0, 0])
    for row in rows:
        by_score[row["score"]][0 if row["truth"] else 1] += 1
    tp = fp = 0
    auc = ap = 0.0
    for score in sorted(by_score, reverse=True):
        p, n = by_score[score]
        auc += n * (tp + 0.5 * p) / (positives * negatives)
        tp += p
        fp += n
        ap += (p / positives) * tp / (tp + fp)
    return auc, ap


def metrics(rows):
    if not rows:
        return {}
    n = len(rows)
    counts = Counter()
    bins = defaultdict(list)
    for r in rows:
        decision, truth = r["decision"], r["truth"]
        counts["positive" if truth else "negative"] += 1
        counts[("abstain" if decision == "abstain" else
                "tp" if decision == "support" and truth else
                "fp" if decision == "support" else
                "fn_decided" if truth else "tn")] += 1
        if decision == "abstain":
            counts["abstain_positive" if truth else "abstain_negative"] += 1
        bins[min(9, int(r["score"] * 10))].append(r)
    tp, fp = counts["tp"], counts["fp"]
    fn = counts["positive"] - tp
    decided = n - counts["abstain"]
    wrong = fp + counts["fn_decided"]
    precision = tp / (tp + fp) if tp + fp else None
    recall = tp / counts["positive"] if counts["positive"] else None
    f1 = 2 * tp / (2 * tp + fp + fn) if 2 * tp + fp + fn else None
    ece = sum(len(b) / n * abs(statistics.mean(r["score"] for r in b)
              - statistics.mean(r["truth"] for r in b)) for b in bins.values())
    auc, ap = ranking_metrics(rows)
    return {
        "n": n, "decided": decided, "abstained": counts["abstain"],
        "wrong_decisions": wrong, "coverage": decided / n,
        "error_given_decision": wrong / decided if decided else None,
        "support_precision": precision, "support_recall": recall, "support_f1": f1,
        "false_positive_rate": fp / counts["negative"] if counts["negative"] else None,
        "false_negative_rate": fn / counts["positive"] if counts["positive"] else None,
        "confusion": {"tp": tp, "fp": fp, "tn_decided": counts["tn"],
                      "fn_decided": counts["fn_decided"], "abstained": counts["abstain"],
                      "abstain_positive": counts["abstain_positive"],
                      "abstain_negative": counts["abstain_negative"]},
        "mean_query_cost": statistics.mean(r["cost"] for r in rows),
        "mean_loss": statistics.mean(loss(r) for r in rows),
        "brier": statistics.mean((r["score"] - r["truth"]) ** 2 for r in rows),
        "ece_10": ece, "roc_auc": auc, "average_precision": ap,
    }


def evaluate(train, test, budget=5, confidence=0.90):
    policy = BudgetPolicy(train, budget=budget, confidence=confidence)
    blind = BudgetPolicy(train, budget=budget, confidence=confidence, use_regime=False)
    order = best_order(train, policy, budget)
    naive = CategoricalNaiveBayes(train, order=order, budget=budget, confidence=confidence)
    methods = {
        "fixed_order": (policy, "fixed", ("archive", "replica", "primary", "review")),
        "trained_static": (policy, "fixed", order),
        "naive_bayes": (naive, "naive_bayes", ()),
        "adaptive": (policy, "adaptive", ()),
        "adaptive_no_regime": (blind, "adaptive", ()),
        "full_consensus": (policy, "consensus", ()),
    }
    outputs = {
        name: [run_case(r, p, kind, seq, budget) for r in test]
        for name, (p, kind, seq) in methods.items()
    }
    return outputs, order


def example_cases(rows):
    """Include the first case for each action and up to 20 decided errors."""
    selected = {}
    seen_actions = set()
    errors = 0
    for row in rows:
        decision = row["decision"]
        wrong = decision != "abstain" and (decision == "support") != row["truth"]
        if decision not in seen_actions or (wrong and errors < 20):
            selected[row["id"]] = {k: row[k] for k in
                                   ("id", "family", "truth", "decision", "score", "cost", "trace")}
        seen_actions.add(decision)
        errors += int(wrong)
    return list(selected.values())


def paired_interval(a, b, seed=20261220, repetitions=2000):
    groups = defaultdict(list)
    for x, y in zip(a, b, strict=True):
        if x["id"] != y["id"]:
            raise ValueError("Paired rows are not aligned.")
        groups[x["family"]].append(loss(x) - loss(y))
    keys = sorted(groups)
    if len(keys) < 2:
        return None
    rng = random.Random(seed)
    samples = []
    for _ in range(repetitions):
        selected = rng.choices(keys, k=len(keys))
        samples.append(statistics.mean(v for k in selected for v in groups[k]))
    samples.sort()
    return {"difference": statistics.mean(v for g in groups.values() for v in g),
            "lower": samples[int(0.025 * (repetitions - 1))],
            "upper": samples[int(0.975 * (repetitions - 1))],
            "families": len(keys), "repetitions": repetitions}


def profile(train, test):
    tracemalloc.start()
    start = time.perf_counter()
    policy = BudgetPolicy(train)
    fit_seconds = time.perf_counter() - start
    timings = []
    for case in test:
        start = time.perf_counter()
        policy.run(case["regime"], lambda s: observe(case, s))
        timings.append((time.perf_counter() - start) * 1000)
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    timings.sort()
    return {"platform": platform.platform(), "python": platform.python_version(),
            "fit_seconds": fit_seconds, "inference_p50_ms": statistics.median(timings),
            "inference_p95_ms": timings[int(0.95 * (len(timings) - 1))],
            "peak_traced_bytes": peak, "note": "Single local run with tracemalloc enabled."}


def figure(summary):
    labels = {"fixed_order": "Fixed order", "trained_static": "Trained static",
              "naive_bayes": "Naive Bayes", "adaptive": "Adaptive",
              "adaptive_no_regime": "No regime", "full_consensus": "Full consensus"}
    width, height = 660, 50 + 48 * len(summary)
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-label="Decision coverage by method">',
             '<rect width="100%" height="100%" fill="#f6f8fc"/>',
             '<g font-family="system-ui,sans-serif" fill="#17243a">',
             '<text x="16" y="26" font-size="17" font-weight="700">Held-out decision coverage</text>']
    for i, (name, m) in enumerate(summary.items()):
        y = 45 + i * 48
        parts += [f'<text x="16" y="{y+18}" font-size="13">{labels[name]}</text>',
                  f'<rect x="205" y="{y}" width="350" height="24" rx="4" fill="#dce4ef"/>',
                  f'<rect x="205" y="{y}" width="{350*m["coverage"]:.2f}" height="24" rx="4" fill="#2463a8"/>',
                  f'<text x="565" y="{y+18}" font-size="13">{100*m["coverage"]:.1f}%</text>']
    return "\n".join(parts + ["</g></svg>"]) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=DATA)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    parser.add_argument("--profile", action="store_true")
    args = parser.parse_args()
    train, validation, test = load_data(args.data)
    outputs, order = evaluate(train, test)
    summary = {name: metrics(rows) for name, rows in outputs.items()}
    all_rows = train + validation + test
    repeats = {}
    for seed in SEEDS:
        tr, _, te = split_families(all_rows, seed)
        result, _ = evaluate(tr, te)
        repeats[str(seed)] = {name: metrics(rows) for name, rows in result.items()}
    sensitivity = {}
    for budget in (0, 1, 3, 5, 7):
        for confidence in (0.80, 0.90, 0.95):
            p = BudgetPolicy(train, budget=budget, confidence=confidence)
            rows = [run_case(r, p, "adaptive", (), budget) for r in test]
            sensitivity[f"budget={budget},confidence={confidence:.2f}"] = metrics(rows)
    validation_outputs, _ = evaluate(train, validation)
    report = {
        "benchmark": "AIHPRA Research Benchmark v1.0",
        "data": "synthetic; no independent applications",
        "split_seed": 17, "budget": 5, "confidence": 0.90,
        "costs": COSTS, "loss_weights": {"wrong": WRONG_COST, "abstain": ABSTAIN_COST, "query": QUERY_COST},
        "families": {name: len({r["family"] for r in rows}) for name, rows in
                     (("train", train), ("validation", validation), ("test", test))},
        "dataset_summary": {name: {"cases": len(rows),
                                   "support": sum(r["truth_present"] == r["claim_present"] for r in rows),
                                   "regimes": dict(Counter(r["regime"] for r in rows))}
                            for name, rows in (("train", train), ("validation", validation), ("test", test))},
        "trained_static_order": order, "test": summary,
        "validation": {name: metrics(rows) for name, rows in validation_outputs.items()},
        "adaptive_minus_static_loss": paired_interval(outputs["adaptive"], outputs["trained_static"]),
        "repeated_splits": repeats, "sensitivity": sensitivity,
        "example_cases": example_cases(outputs["adaptive"]),
        "adaptive_errors": [
            {k: r[k] for k in ("id", "family", "truth", "decision", "trace", "score")}
            for r in outputs["adaptive"]
            if r["decision"] != "abstain" and (r["decision"] == "support") != r["truth"]
        ][:20],
    }
    args.output.mkdir(parents=True, exist_ok=True)
    (args.output / "results.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
    (args.output / "coverage.svg").write_text(figure(summary))
    if args.profile:
        (args.output / "environment.json").write_text(json.dumps(profile(train, test), indent=2) + "\n")
    print(json.dumps({name: {"coverage": round(m["coverage"], 3),
                           "wrong": m["wrong_decisions"], "loss": round(m["mean_loss"], 3)}
                      for name, m in summary.items()}, indent=2))


if __name__ == "__main__":
    main()
