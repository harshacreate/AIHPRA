"""Compare control states only for like-for-like page captures within one account."""

import ipaddress
import json
from .accounts import db, digest
from .collect import InputError, parse_target


def domain_url(raw):
    p = parse_target(raw)
    try:
        ipaddress.ip_address(p.hostname)
    except ValueError:
        # Numeric shorthand hosts can be interpreted as IP literals by resolvers.
        if p.hostname.rstrip(".").rsplit(".", 1)[-1].isalpha() or p.hostname.rstrip(
            "."
        ).rsplit(".", 1)[-1].startswith("xn--"):
            return p.geturl()
    raise InputError(
        "Enter the deployed site's public domain name. Localhost and IP addresses are outside this assessment."
    )


def record(uid, target, capture, report):
    media = next(
        (
            v.partition(";")[0].strip().lower()
            for k, v in capture.headers
            if k.lower() == "content-type"
        ),
        "",
    )
    key = digest(
        json.dumps(
            [
                report["version"],
                target,
                capture.final_url,
                media,
                capture.status,
                capture.complete,
                report.get("context", {}).get("rules"),
                report.get("context", {}).get("corpus"),
                report.get("context", {}).get("verifier"),
                report.get("context", {}).get("authentication"),
                report.get("context", {}).get("settings"),
            ]
        )
    )
    states = {c["id"]: c["status"] for c in report["checks"]}
    summary = {
        "previous": None,
        "improved": [],
        "regressed": [],
        "unchangedReview": [],
        "coverageChanged": [],
    }
    with db() as conn:
        conn.execute("BEGIN IMMEDIATE")
        prior = conn.execute(
            "SELECT report_id,captured,states FROM deployments WHERE user_id=? AND page_key=?",
            (uid, key),
        ).fetchone()
        if prior:
            summary["previous"] = {"id": prior["report_id"], "time": prior["captured"]}
            old = json.loads(prior["states"])
            for control, current in states.items():
                before = old.get(control, "unassessed")
                if before == current == "review":
                    summary["unchangedReview"].append(control)
                elif before != current:
                    if "unassessed" in (before, current):
                        group = "coverageChanged"
                    else:
                        group = "improved" if current == "observed" else "regressed"
                    summary[group].append(control)
        conn.execute(
            """INSERT INTO deployments VALUES(?,?,?,?,?) ON CONFLICT(user_id,page_key)
                     DO UPDATE SET report_id=excluded.report_id,captured=excluded.captured,states=excluded.states
                     WHERE deployments.captured<=excluded.captured""",
            (uid, key, report["id"], report["time"], json.dumps(states)),
        )
        conn.execute(
            """DELETE FROM deployments WHERE user_id=? AND page_key IN
                      (SELECT page_key FROM deployments WHERE user_id=? ORDER BY captured DESC LIMIT -1 OFFSET 100)""",
            (uid, uid),
        )
    return summary
