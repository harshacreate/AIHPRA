"""Run from the project root using python -m scripts.evaluate_language."""

import json
from aihpra.halluscope import ROOT
from aihpra.replay import MODEL_ID, REVISION, THRESHOLD, replay


def evaluate():
    rows = []
    for pair in json.loads((ROOT / "research/language-pairs.json").read_text()):
        result = replay(
            {"claim": pair["claim"], "passages": [pair["passage"]], "citation": 0}
        )["pairs"][0]
        rows.append(
            dict(
                id=pair["id"],
                expected=pair["expected"],
                predicted=result["label"],
                score=result["score"],
            )
        )
    labels = ["entailment", "contradiction", "neutral"]
    matrix = {label: dict.fromkeys(labels, 0) for label in labels}
    for row in rows:
        matrix[row["expected"]][row["predicted"]] += 1
    macro = 0
    for label in labels:
        tp = matrix[label][label]
        macro += (
            2
            * tp
            / (sum(matrix[label].values()) + sum(matrix[x][label] for x in labels))
        )
    return dict(
        model=MODEL_ID,
        revision=REVISION,
        cases=len(rows),
        correct=sum(r["expected"] == r["predicted"] for r in rows),
        macroF1=round(macro / len(labels), 3),
        threshold=THRESHOLD,
        belowThreshold=sum(r["score"] < THRESHOLD for r in rows),
        confusion=matrix,
        results=rows,
    )


if __name__ == "__main__":
    print(json.dumps(evaluate(), indent=2))
