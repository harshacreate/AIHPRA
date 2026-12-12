"""Evaluate failure attribution on the labeled structured-trace suite."""

import json
from collections import Counter
from .halluscope import ROOT, audit, EXPLANATIONS


def evaluate():
    cases = json.loads((ROOT / "research/traces.json").read_text())
    matrix = Counter()
    baseline = 0
    for case in cases:
        trace = case["trace"]
        guess = audit(trace)["cause"]
        matrix[case["expected"], guess] += 1
        # Ablation that only checks agreement with the first observed value.
        value = trace["evidence"][0]["value"] if trace["evidence"] else "unknown"
        simple = "grounded" if value == trace["claim"]["value"] else "contradiction"
        baseline += simple == case["expected"]
    rows = []
    for label in EXPLANATIONS:
        tp = matrix[label, label]
        actual = sum(v for (a, _), v in matrix.items() if a == label)
        predicted = sum(v for (_, p), v in matrix.items() if p == label)
        rows.append(
            {
                "label": label,
                "cases": actual,
                "correct": tp,
                "f1": 2 * tp / (actual + predicted) if actual + predicted else 0,
            }
        )
    return {
        "cases": len(cases),
        "correct": sum(r["correct"] for r in rows),
        "baselineCorrect": baseline,
        "macroF1": round(sum(r["f1"] for r in rows) / len(rows), 3),
        "classes": rows,
        "design": "Authored synthetic regression traces. These scores measure rule coverage on this fixture set.",
    }


if __name__ == "__main__":
    print(json.dumps(evaluate(), indent=2))
