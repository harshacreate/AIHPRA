"""Compare recorded case tables and stop at the first different case or field."""

import argparse
import csv
import math
from itertools import zip_longest
from pathlib import Path

TABLES = (
    "responses.csv",
    "judgments.csv",
    "errors.csv",
    "language.csv",
    "application-groups.csv",
    "comparison-cases.csv",
)


def same_decision(expected, measured):
    """Compare confidence scores at all four cutoffs in the frozen language study."""
    a, b = float(expected), float(measured)
    return (
        0 <= a <= 1 and 0 <= b <= 1
        and math.isclose(a, b, rel_tol=0, abs_tol=0.001)
        and all((a >= t) == (b >= t) for t in (0.70, 0.80, 0.90, 0.95))
    )


def compare_table(reference, actual, *, cross_platform=False):
    with reference.open(newline="") as left, actual.open(newline="") as right:
        gold, measured = csv.DictReader(left), csv.DictReader(right)
        if gold.fieldnames != measured.fieldnames:
            raise ValueError(
                f"{reference.name}: header {gold.fieldnames} != {measured.fieldnames}"
            )
        for line, (a, b) in enumerate(zip_longest(gold, measured), 2):
            row = a or b
            key = " ".join(
                f"{k}={row[k]}"
                for k in (
                    "id",
                    "method",
                    "group",
                    "family",
                    "split",
                    "route",
                    "passage",
                )
                if k in row
            )
            if a is None or b is None:
                raise ValueError(
                    f"{reference.name} line {line} {key}: missing or extra row"
                )
            for col in gold.fieldnames:
                if a[col] == b[col]:
                    continue
                if (
                    cross_platform and reference.name == "language.csv"
                    and col == "score" and same_decision(a[col], b[col])
                ):
                    print(f"Model score variation at {key}: {a[col]} to {b[col]}")
                else:
                    raise ValueError(
                        f"{reference.name} line {line} {key}: {col} expected {a[col]!r}, got {b[col]!r}"
                    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference", type=Path)
    parser.add_argument("actual", type=Path)
    parser.add_argument("tables", nargs="*", default=TABLES)
    parser.add_argument(
        "--cross-platform", action="store_true",
        help="Allow language score differences up to 0.001 when all decisions match.",
    )
    args = parser.parse_args()
    for name in args.tables:
        compare_table(args.reference / name, args.actual / name, cross_platform=args.cross_platform)
        print("Matched", name)


if __name__ == "__main__":
    main()
