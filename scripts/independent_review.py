"""Offline coordinator for two blinded reviewers. Keep private study folders outside the repo."""

import argparse
import csv
import hashlib
import json
import math
import os
import re
import tempfile
from collections import Counter
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path

from aihpra.assurance import RULES, VERIFIER
from aihpra.halluscope import audit, validate_trace
from aihpra.replay import replay
from aihpra.selection import language_input, neural_judgment
from scripts.capstone_eval import LABELS, old_predictions

FIELDS = ["id", "evidence_value", "judgment", "release", "faults", "rationale"]
DOMAINS = {
    "evidence_value": {"present", "missing", "unknown", "conflicting"},
    "judgment": set(LABELS),
    "release": {"release", "withhold"},
}
FAULTS = {
    "retrieval_gap",
    "citation_drift",
    "scope_drift",
    "insufficient_evidence",
    "contradiction",
    "stale_context",
    "truncated",
    "inapplicable",
    "missing_context",
    "guidance_only",
    "conflicting_evidence",
}
TOKEN = re.compile(r"[A-Za-z][A-Za-z0-9_-]{0,39}\Z")
SENSITIVE = re.compile(
    r"(?:https?://(?![\w.-]+\.example(?:/|\b))|[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}|(?:authorization|api-key|bearer|(?<!-)\bcookie|\btoken|password)\s*[: =])",
    re.IGNORECASE,
)


def require(ok, message):
    if not ok:
        raise ValueError(message)


def read(path):
    return json.loads(path.read_text())


@contextmanager
def new_study_file(path):
    """Publish a complete private file only if its final name is still unused."""
    with tempfile.NamedTemporaryFile(
        mode="w",
        encoding="utf-8",
        newline="",
        dir=path.parent,
        prefix=".study-",
        delete=False,
    ) as tmp:
        try:
            yield tmp
            tmp.flush()
            os.fsync(tmp.fileno())
            os.link(tmp.name, path)
        finally:
            os.unlink(tmp.name)


def save(path, data):
    with new_study_file(path) as f:
        json.dump(data, f, sort_keys=True, indent=2)
        f.write("\n")


def digest(data):
    return hashlib.sha256(
        json.dumps(data, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()


def sheet(path, rows, fields=FIELDS):
    with new_study_file(path) as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)


def split_apps(apps):
    ids = sorted(set(apps), key=lambda app: digest(["field-protocol-1", app]))
    require(
        len(ids) >= 3,
        "Enroll at least three distinct developer-owned applications first.",
    )
    ntest = math.ceil(len(ids) / 2)
    return {app: ("test" if i < ntest else "development") for i, app in enumerate(ids)}


def owner_split(apps):
    owners = [app.get("ownerCode") for app in apps]
    require(
        all(isinstance(o, str) and TOKEN.fullmatch(o) for o in owners)
        and len(set(owners)) >= 3,
        "Enroll at least three distinct consenting owners using private owner codes.",
    )
    split = split_apps(owners)
    return {app["app"]: split[app["ownerCode"]] for app in apps}


def validate_case(case):
    require(
        case.get("claimProvenance") in ("natural", "altered"),
        "Record case provenance as natural or altered before review.",
    )
    require(
        set(case) == {"artifacts", "trace", "claimProvenance"}
        and validate_trace(case["trace"]),
        "Invalid case or trace.",
    )
    trace = case["trace"]
    require(
        set(trace) == {"claim", "evidence", "retrieved"},
        "Remove output and extra trace fields.",
    )
    refs = set()
    require(
        isinstance(case["artifacts"], list) and case["artifacts"],
        "Supply redacted capture excerpts.",
    )
    for a in case["artifacts"]:
        require(
            set(a) == {"capture", "route", "status", "complete", "excerpt"}
            and all(TOKEN.fullmatch(a[k]) for k in ("route", "capture"))
            and type(a["status"]) is int
            and 100 <= a["status"] <= 599
            and type(a["complete"]) is bool,
            "Invalid response excerpt.",
        )
        require(
            isinstance(a["excerpt"], str)
            and 0 < len(a["excerpt"].strip()) <= 2000
            and not SENSITIVE.search(a["excerpt"]),
            "Review and redact the response excerpt.",
        )
        refs.add((a["capture"], a["route"]))
    for key, rows in [("citation", [trace["claim"]]), ("id", trace["evidence"])]:
        for row in rows:
            require(
                set(row)
                <= {
                    "control",
                    "scope",
                    "value",
                    "capture",
                    "route",
                    key,
                    "kind",
                    "coverage",
                    "truncated",
                }
                and all(
                    TOKEN.fullmatch(row.get(k, "")) for k in (key, "route", "capture")
                ),
                "Trace must contain only typed values and pseudonyms.",
            )
            require(
                (row["capture"], row["route"]) in refs,
                "Missing underlying capture or route excerpt.",
            )


def prospective_split(apps, development):
    """External confirmation only. All development must finish before intake."""
    require(isinstance(development, list), "Supply an exclusion roster.")
    require(len(apps) >= 5, "Enroll at least five independently developed applications.")
    for field in ("app", "ownerCode", "familyCode"):
        values = []
        for app in [*apps, *development]:
            require(isinstance(app, dict) and isinstance(app.get(field), str)
                    and TOKEN.fullmatch(app[field]), f"Invalid {field} in roster.")
            values.append(app[field].casefold())
        current = set(values[:len(apps)])
        require(len(current) == len(apps), f"Repeated {field} in external wave.")
        require(current.isdisjoint(values[len(apps):]), f"Development overlap in {field}.")
    receipts = set()
    for app in apps:
        require(app.get("independentlyDeveloped") is True,
                "Confirm independence for each application.")
        receipt = app.get("receiptSha256")
        require(isinstance(receipt, str) and re.fullmatch("[a-f0-9]{64}", receipt)
                and receipt not in receipts, "Each app needs its own consent receipt.")
        receipts.add(receipt)
        cases = app.get("cases")
        require(isinstance(cases, list) and all(isinstance(c, dict) for c in cases),
                "Expected an array of claim records.")
        require(any(c.get("claimProvenance") == "natural" for c in cases),
                "Include an ordinary unmodified claim per application.")
    return {a["app"]: "test" for a in apps}


def check_adjudicator(dest, adjudicator):
    if read(dest / "commitment.json").get("external"):
        for seat in "AB":
            reviewer = read(dest / f"sealed-{seat}.json")["reviewer"]
            require(adjudicator.casefold() != reviewer.casefold(),
                    "External review requires a separate adjudicator.")


def cluster_interval(groups, iterations=2000):
    """Ratio of sums, resampling independent units and keeping all their cases."""
    import random
    units = [groups[g] for g in sorted(groups) if groups[g][1]]
    if len(units) < 2:
        return None
    rng = random.Random(814)
    samples = []
    for _ in range(iterations):
        picks = rng.choices(units, k=len(units))
        samples.append(sum(n for n, _ in picks) / sum(d for _, d in picks))
    samples.sort()
    return [round(samples[int(p * (iterations - 1))], 5) for p in (.025, .975)]


def paired_intervals(cases, a, b):
    from collections import defaultdict
    groups = defaultdict(lambda: defaultdict(lambda: [0, 0]))
    for row in cases:
        if row["claimProvenance"] != "natural":
            continue
        key, app = row["id"], row["app"]

        def record(measure, value):
            counts = groups[measure][app]
            counts[0] += int(value)
            counts[1] += 1

        record("Initial release agreement", a[key]["release"] == b[key]["release"])
        if row["ungatedDecision"] == "ineligible":
            continue
        valid = row["goldRelease"] == "release"
        allowed = row["gatedDecision"] == "release"
        record("Incorrect releases prevented per eligible claim", not valid and not allowed)
        record("Correct releases lost per eligible claim", valid and not allowed)
        record("Correct retention" if valid else "Unsupported acceptance", allowed)
    return {metric: cluster_interval(groups[metric]) for metric in (
        "Initial release agreement", "Incorrect releases prevented per eligible claim",
        "Correct releases lost per eligible claim", "Correct retention", "Unsupported acceptance")}


def prepare(intake, dest, *, development=None):
    apps = read(intake)
    require(
        isinstance(apps, list) and all(isinstance(a, dict) for a in apps),
        "Expected an application roster.",
    )
    require(all(isinstance(a.get("app"), str) for a in apps), "Missing app code.")
    ids = [a["app"] for a in apps]
    require(
        all(TOKEN.fullmatch(i) for i in ids) and len(set(ids)) == len(ids),
        "Use distinct anonymous app codes.",
    )
    external = development is not None
    exclusions = read(development) if external else []
    parts = prospective_split(apps, exclusions) if external else owner_split(apps)
    rows = []
    seen = set()
    for app in apps:
        require(
            app.get("redactionReviewed") is True and app.get("ownerAuthorized") is True,
            "Missing permission or redaction review.",
        )
        receipt = intake.parent / "consents" / (app["app"] + ".txt")
        require(
            not receipt.is_symlink() and receipt.is_file() and receipt.stat().st_size > 0
            and hashlib.sha256(receipt.read_bytes()).hexdigest()
            == app["receiptSha256"],
            "Consent receipt changed.",
        )
        require(app["cases"], "Every application requires cases.")
        for case in app["cases"]:
            validate_case(case)
            fingerprint = digest({k: case[k] for k in ("artifacts", "trace")})
            require(
                fingerprint not in seen, "Duplicate case; check for cross-app leakage."
            )
            seen.add(fingerprint)
            cid = "C-" + digest([app["app"], fingerprint])[:12]
            rows.append(dict(id=cid, app=app["app"], split=parts[app["app"]], **case))
    rows.sort(key=lambda x: x["id"])
    dest.mkdir(mode=0o700, parents=True, exist_ok=False)
    save(dest / "roster.json", rows)
    save(
        dest / "commitment.json",
        {
            "schema": "field/3" if external else "field/2",
            "external": external,
            "developmentSha256": digest(exclusions) if external else None,
            "owners": len({a["ownerCode"] for a in apps}),
            "inputSha256": digest(apps),
            "rosterSha256": digest(rows),
            "split": parts,
        },
    )
    for reviewer in ("A", "B"):
        folder = dest / reviewer
        folder.mkdir()
        cases = sorted(rows, key=lambda r: digest([reviewer, r["id"]]))
        save(
            folder / "cases.json",
            [{k: r[k] for k in ("id", "artifacts", "trace")} for r in cases],
        )
        sheet(folder / "labels.csv", [{"id": r["id"]} for r in cases])
    return rows


def roster(dest):
    rows = read(dest / "roster.json")
    require(
        digest(rows) == read(dest / "commitment.json")["rosterSha256"],
        "Committed roster changed.",
    )
    return rows


PARSER_FIELDS = ["id", "evidence_value", "rationale"]


def parser_wave(dest):
    return read(dest / "commitment.json").get("schema") == "parser/1"


def parse_label(r, *, parser=False):
    if parser:
        require(
            set(r) == set(PARSER_FIELDS)
            and r["evidence_value"] in {"present", "missing", "unknown"}
            and bool((r["rationale"] or "").strip()),
            "Supply an observed value and evidence rationale for each response.",
        )
        return r

    require(
        set(FIELDS) == set(r) and all(r.get(k) in d for k, d in DOMAINS.items()),
        "Missing label or invalid vocabulary.",
    )
    faults = sorted(r["faults"].split("|")) if r["faults"] != "none" else []
    require(
        set(faults) <= FAULTS and len(set(faults)) == len(faults),
        "Enter distinct fault codes or none.",
    )
    require(bool(r["rationale"].strip()), "Enter the evidence-based rationale.")
    require(
        (r["judgment"] == "supported") == (r["release"] == "release"),
        "Resolve inconsistent release and judgment labels.",
    )
    return {**r, "faults": faults}


def load_labels(path, *, parser=False):
    with path.open(newline="") as f:
        rows = [parse_label(r, parser=parser) for r in csv.DictReader(f)]
    require(len({r["id"] for r in rows}) == len(rows), "Duplicate case ID.")
    return {r["id"]: r for r in rows}


def seal(dest, seat, reviewer, labels):
    require(seat in ("A", "B"), "Unknown review seat.")
    require(TOKEN.fullmatch(reviewer), "Use a private reviewer pseudonym.")
    rows = roster(dest)
    other = dest / ("sealed-B.json" if seat == "A" else "sealed-A.json")
    if other.exists():
        require(
            read(other)["reviewer"].casefold() != reviewer.casefold(), "Two distinct reviewers are required."
        )
    items = load_labels(labels, parser=parser_wave(dest))
    require(
        set(items) == {r["id"] for r in rows}, "Label every assigned case exactly once."
    )
    payload = {
        "seat": seat,
        "reviewer": reviewer,
        "beforeOutputs": True,
        "sealedUtc": datetime.now(UTC).isoformat(),
        "rosterSha256": digest(rows),
        "labels": items,
    }
    save(dest / f"sealed-{seat}.json", dict(payload, sha256=digest(payload)))


def agreement(a, b):
    require(len(a) == len(b), "Unequal pairing.")
    n = len(a)
    same = sum(x == y for x, y in zip(a, b))
    if not n:
        return {"agreed": 0, "n": 0, "kappa": None}
    x, y = Counter(a), Counter(b)
    chance = sum(x[k] * y[k] for k in x)
    return {
        "agreed": same,
        "n": n,
        "kappa": (same * n - chance) / (n * n - chance) if chance != n * n else None,
    }


def paired(dest):
    rows = roster(dest)
    sealed = []
    for key in ("A", "B"):
        s = read(dest / f"sealed-{key}.json")
        checksum = s.pop("sha256")
        require(
            digest(s) == checksum and s["rosterSha256"] == digest(rows)
            and s["seat"] == key and s["beforeOutputs"] is True
            and set(s["labels"]) == {r["id"] for r in rows},
            "Sealed packet changed.",
        )
        sealed.append(s)
    require(sealed[0]["reviewer"].casefold() != sealed[1]["reviewer"].casefold(), "Reviewers must differ.")
    return rows, sealed[0]["labels"], sealed[1]["labels"]


def disputed(a, b, dimensions=(*DOMAINS, "faults")):
    return [i for i in a if any(a[i][k] != b[i][k] for k in dimensions)]


def reconcile(dest):
    rows, a, b = paired(dest)
    parser = parser_wave(dest)
    fields = PARSER_FIELDS if parser else FIELDS
    dimensions_to_score = ("evidence_value",) if parser else (*DOMAINS, "faults")
    ids = disputed(a, b, dimensions_to_score)
    dimensions = {}
    for split in ("development", "test", "all"):
        eligible = [r["id"] for r in rows if split in ("all", r["split"])]
        dimensions[split] = {
            k: agreement(
                [json.dumps(a[i][k]) for i in eligible],
                [json.dumps(b[i][k]) for i in eligible],
            )
            for k in dimensions_to_score
        }
    expected_agreement = {
        "dimensions": dimensions,
        "disagreements": [{"id": i, "A": a[i], "B": b[i]} for i in ids],
    }
    path = dest / "agreement.json"
    try:
        save(path, expected_agreement)
    except FileExistsError:
        require(
            read(path) == expected_agreement,
            "Existing agreement differs from the sealed ratings.",
        )
    try:
        sheet(dest / "adjudication.csv", [{"id": i} for i in ids], fields)
    except FileExistsError:
        # The coordinator may already have entered some or all decisions.
        with (dest / "adjudication.csv").open(newline="") as f:
            entered = csv.DictReader(f)
            require(
                entered.fieldnames == fields
                and sorted(row["id"] for row in entered) == sorted(ids),
                "Existing adjudication sheet has different cases. Preserve it and review its IDs.",
            )


def predictions(cases):
    _, frozen = old_predictions([], cases)
    for c, old in zip(cases, frozen):
        t = c["trace"]
        matches = [e for e in t["evidence"] if e["id"] == t["claim"]["citation"]]
        linked = len(matches) == 1 and matches[0]["control"] == t["claim"]["control"]
        current = audit(t)
        data = language_input(t)
        n = replay(data) if data else None
        yield {
            "citation-match": (
                "supported" if linked else "insufficient-evidence",
                None,
            ),
            "starting-release": (old["judgment"], sorted(old["failures"])),
            "structured": (current["judgment"], sorted(current["failures"])),
            "nli-only": (neural_judgment(n), None),
        }


def metrics(rows):
    supported = [r for r in rows if r["release"] == "release"]
    withheld = [r for r in rows if r["release"] == "withhold"]
    diagnosable = [r for r in rows if r["faults"] is not None]
    return {
        "cases": len(rows),
        "unsupportedAccepted": sum(r["judgment"] == "supported" for r in withheld),
        "unsupportedDenominator": len(withheld),
        "supportedRetained": sum(r["judgment"] == "supported" for r in supported),
        "supportedDenominator": len(supported),
        "abstained": sum(r["judgment"] in LABELS[2:] for r in rows),
        "unavailable": sum(r["judgment"] == "unavailable" for r in rows),
        "judgmentsCorrect": sum(r["gold"] == r["judgment"] for r in rows),
        "exactFaults": sum(r["faults"] == r["goldFaults"] for r in diagnosable)
        if diagnosable
        else None,
        "faultDenominator": len(diagnosable),
    }


def release_study(cases):
    """Both policies see the same determinate candidates and adjudicated labels."""
    decisions = []
    for case in cases:
        eligible = case["claimValue"] in ("present", "missing")
        judgment = case["judgment"]
        gated = (
            "release"
            if judgment == "supported"
            else "reject"
            if judgment == "contradicted"
            else "abstain"
        )
        decisions.append(
            {
                **case,
                "ungatedDecision": "release" if eligible else "ineligible",
                "gatedDecision": gated if eligible else "ineligible",
            }
        )
    strata = {}
    for kind in ("natural", "altered", "unclassified"):
        rows = [r for r in decisions if r["claimProvenance"] == kind]
        eligible = [r for r in rows if r["ungatedDecision"] != "ineligible"]
        correct = sum(r["goldRelease"] == "release" for r in eligible)
        summary = {
            "cases": len(rows),
            "applications": len({r["app"] for r in rows}),
            "eligible": len(eligible),
            "ineligible": len(rows) - len(eligible),
            "correctEligible": correct,
            "incorrectEligible": len(eligible) - correct,
        }
        for policy in ("ungated", "gated"):
            key = policy + "Decision"
            released = [r for r in eligible if r[key] == "release"]
            summary[policy] = {
                "released": len(released),
                "incorrectReleases": sum(
                    r["goldRelease"] == "withhold" for r in released
                ),
                "correctRetained": sum(r["goldRelease"] == "release" for r in released),
                "abstentions": sum(r[key] == "abstain" for r in eligible),
                "rejections": sum(r[key] == "reject" for r in eligible),
            }
        strata[kind] = summary
    return {
        "schema": "paired-release/2",
        "verifier": VERIFIER,
        "rules": RULES,
        "scope": "verifier on transcribed evidence",
        "strata": strata,
        "cases": decisions,
    }


def save_matching(path, payload):
    try:
        save(path, payload)
    except FileExistsError:
        require(
            read(path) == payload,
            f"Existing {path.name} differs; inspect the preserved result.",
        )


def score(dest, adjudicator):
    require(not parser_wave(dest), "Use score-parser for a parser pack.")
    require(TOKEN.fullmatch(adjudicator), "Record adjudicator code.")
    rows, a, b = paired(dest)
    check_adjudicator(dest, adjudicator)
    resolved = load_labels(dest / "adjudication.csv")
    require(
        set(resolved) == set(disputed(a, b)),
        "Resolve every disagreement and give the reason.",
    )
    gold = {**a, **resolved}
    final = {"adjudicator": adjudicator, "rosterSha256": digest(rows), "labels": gold}
    lock = dest / "adjudicated.json"
    if lock.exists():
        require(read(lock) == final, "Adjudicated labels changed after locking.")
    else:
        save(lock, final)
    held = [r for r in rows if r["split"] == "test"]
    out = []
    policy_cases = []
    for c, pred in zip(held, predictions(held)):
        g = gold[c["id"]]
        policy_cases.append(
            {
                "id": c["id"],
                "app": c["app"],
                "claimProvenance": c.get("claimProvenance", "unclassified"),
                "claimValue": c["trace"]["claim"]["value"],
                "goldRelease": g["release"],
                "judgment": pred["structured"][0],
            }
        )
        for method, (j, faults) in pred.items():
            out.append(
                {
                    "id": c["id"],
                    "app": c["app"],
                    "method": method,
                    "judgment": j,
                    "gold": g["judgment"],
                    "release": g["release"],
                    "faults": faults,
                    "goldFaults": g["faults"],
                }
            )
    save_matching(
        dest
        / (
            "test-results-v2.json"
            if read(dest / "commitment.json").get("schema") == "field/1"
            else "test-results.json"
        ),
        {
            "labelSha256": digest(final),
            "verifier": VERIFIER,
            "rules": RULES,
            "applications": len({r["app"] for r in held}),
            "methods": {
                m: metrics([r for r in out if r["method"] == m])
                for m in sorted({r["method"] for r in out})
            },
            "cases": out,
        },
    )
    save_matching(
        dest / "release-study-v2.json",
        {**release_study(policy_cases), "labelSha256": digest(final)},
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("prepare")
    p.add_argument("intake", type=Path)
    p.add_argument("folder", type=Path)
    p.add_argument("--external", type=Path, metavar="DEVELOPMENT_JSON",
                   help="Freeze a five-family external test wave against a private exclusion roster.")
    p = sub.add_parser("seal")
    p.add_argument("folder", type=Path)
    p.add_argument("seat", choices=["A", "B"])
    p.add_argument("reviewer")
    p.add_argument("labels", type=Path)
    p.add_argument("--independently-before-outputs", action="store_true", required=True)
    p = sub.add_parser("reconcile")
    p.add_argument("folder", type=Path)
    p = sub.add_parser("score")
    p.add_argument("folder", type=Path)
    p.add_argument("adjudicator")
    a = parser.parse_args()
    if a.cmd == "prepare":
        prepare(a.intake, a.folder, development=a.external)
    elif a.cmd == "seal":
        seal(a.folder, a.seat, a.reviewer, a.labels)
    elif a.cmd == "reconcile":
        reconcile(a.folder)
    else:
        score(a.folder, a.adjudicator)


if __name__ == "__main__":
    main()
