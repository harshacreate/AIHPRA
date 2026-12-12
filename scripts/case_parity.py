"""Compare recorded case tables and stop at the first different case or field."""

import argparse
import csv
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


def compare_table(reference, actual):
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
                if a[col] != b[col]:
                    raise ValueError(
                        f"{reference.name} line {line} {key}: {col} expected {a[col]!r}, got {b[col]!r}"
                    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference", type=Path)
    parser.add_argument("actual", type=Path)
    parser.add_argument("tables", nargs="*", default=TABLES)
    args = parser.parse_args()
    for name in args.tables:
        compare_table(args.reference / name, args.actual / name)
        print("Matched", name)


if __name__ == "__main__":
    main()
