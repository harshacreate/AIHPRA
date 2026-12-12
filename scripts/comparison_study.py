"""A small, frozen comparator regression cohort. All captures are local data."""

import hashlib
import json
from pathlib import Path
from aihpra.assess import assess
from aihpra.assurance import compare, snapshot
from aihpra.collect import Capture


def make_capture(config, corrected):
    origin = "https://comparison.fixture.example"
    media = config.get("media", "text/html")
    headers = [("content-type", media)] if media else []
    if config.get("header", corrected):
        headers.append(("X-Content-Type-Options", "nosniff"))
    cap = Capture(
        origin,
        config.get("status", 200),
        headers,
        "<title>Local fixture</title>",
        config.get("complete", True),
        0,
        origin + config.get("path", "/account"),
    )
    snap = snapshot(
        assess(
            cap,
            "sample",
            settings={"bodyBytes": config.get("limit", 262144)},
            route_secret=b"public comparison fixture",
        )
    )
    if "rules" in config:
        snap["context"]["rules"] = config["rules"]
    if config.get("remove"):
        snap["observations"].pop("nosniff")
    return snap


def evaluate():
    design = (
        Path(__file__).resolve().parents[1]
        / "benchmarks/reviewer/comparator-design.json"
    )
    digest = hashlib.sha256(design.read_bytes()).hexdigest()
    if digest != "cec160321c6f20603b009a22bf84e5862f3f7b8c23e694921ea0bad2a22f5174":
        raise ValueError("Unrecognized comparison fixture protocol")
    rows = []
    for test in json.loads(design.read_text())["cases"]:
        comp = compare(
            make_capture(test["before"], False), make_capture(test["after"], True)
        )
        actual = next(
            row["state"] for row in comp["changes"] if row["control"] == "nosniff"
        )
        rows.append(
            {
                "id": test["id"],
                "expected": test["expect"],
                "actual": actual,
                "reason": " | ".join(comp["reasons"]),
            }
        )
    return {
        "fixtureSha256": digest,
        "cases": len(rows),
        "matched": sum(r["expected"] == r["actual"] for r in rows),
        "expectedImprovements": sum(r["expected"] == "improved" for r in rows),
        "incorrectImprovements": sum(
            r["expected"] != "improved" and r["actual"] == "improved" for r in rows
        ),
        "rows": rows,
    }
