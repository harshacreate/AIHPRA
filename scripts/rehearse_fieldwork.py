"""Exercise the offline coordinator commands on temporary synthetic records; no field measurements."""

import csv
import hashlib
import json
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]


def write_json(path, data):
    path.write_text(json.dumps(data), encoding="utf-8")


def rehearsal(folder):
    def run(*args):
        subprocess.run(
            ["sh", "scripts/fieldwork.sh", str(folder), *args], cwd=ROOT, check=True
        )

    # Private files must never shadow Python dependencies in the image.
    (folder / "json.py").write_text("# Synthetic study file; intentionally empty.\n")
    run("init")
    apps = []
    for i in range(5):
        app = f"app-{i}"
        receipt = str(i).encode() + b"AUTOMATED REHEARSAL ONLY. No participant or owner record."
        (folder / "consents" / (app + ".txt")).write_bytes(receipt)
        fact = {
            "control": "nosniff",
            "value": "present",
            "scope": "response",
            "route": "r1",
            "capture": "c1",
        }
        trace = {
            "claim": dict(fact, citation="e1"),
            "evidence": [dict(fact, id="e1")],
            "retrieved": ["nosniff"],
        }
        apps.append(
            {
                "app": app,
                "ownerCode": f"owner-{i}",
                "familyCode": f"family-{i}",
                "independentlyDeveloped": True,
                "ownerAuthorized": True,
                "redactionReviewed": True,
                "receiptSha256": hashlib.sha256(receipt).hexdigest(),
                "cases": [
                    {
                        "claimProvenance": "natural",
                        "trace": trace,
                        "artifacts": [
                            {
                                "capture": "c1",
                                "route": "r1",
                                "complete": True,
                                "status": 200,
                                "excerpt": f"Rehearsal {i}. X-Content-Type-Options: nosniff.",
                            }
                        ],
                    }
                ],
            }
        )
    write_json(folder / "intake.json", apps)
    run("prepare", "intake.json", "claims", "--external", "development.json")
    parent = json.loads((folder / "claims/roster.json").read_text())
    write_json(
        folder / "responses.json",
        [
            {
                "caseId": r["id"],
                "scheme": "https",
                "status": 200,
                "complete": True,
                "headers": [
                    ["Content-Type", "text/html"],
                    ["X-Content-Type-Options", "nosniff"],
                ],
                "body": "<p>Rehearsal</p>",
            }
            for r in parent
        ],
    )
    run(
        "prepare-parser",
        "claims",
        "responses.json",
        "parser",
        "--owner-consent-and-redaction-checked",
    )
    for pack in ("parser", "claims"):
        for seat in ("A", "B"):
            src = folder / pack / seat / "labels.csv"
            with src.open(newline="") as inp:
                reader = csv.DictReader(inp)
                rows = list(reader)
            returned = f"{pack}-{seat}.csv"
            with (folder / returned).open("w", newline="") as out:
                writer = csv.DictWriter(out, fieldnames=reader.fieldnames)
                writer.writeheader()
                for row in rows:
                    row.update(
                        evidence_value="present",
                        rationale="Temporary generated fixture label.",
                    )
                    if pack == "claims":
                        row.update(
                            judgment="supported", release="release", faults="none"
                        )
                    writer.writerow(row)
            run(
                "seal",
                pack,
                seat,
                "test-" + seat,
                returned,
                "--independently-before-outputs",
            )
        run("reconcile", pack)
    run("score-parser", "parser", "test-adjudicator")
    run("score", "claims", "test-adjudicator")
    run("usability", "usability.csv", "tasks.json")
    run(
        "report",
        "claims",
        "report.md",
        "--parser-pack",
        "parser",
        "--observations",
        "usability.csv",
    )
    report = (folder / "report.md").read_text()
    if "Exact designated values: 5/5" not in report or "undefined (n=0)" not in report:
        raise RuntimeError("Unexpected rehearsal denominators.")
    if not all(r["id"] not in report for r in parent):
        raise RuntimeError("Case identifiers appeared in the aggregate report.")


if __name__ == "__main__":
    with TemporaryDirectory(prefix="aihpra-rehearsal-") as location:
        rehearsal(Path(location))
    print(
        "PASS offline parser, claim and usability commands; synthetic rehearsal removed."
    )
