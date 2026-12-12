"""Private field validation using redacted response fixtures and observed developer tasks."""

import argparse
import csv
import math
import re
import statistics
from collections import Counter
from pathlib import Path

from aihpra.assess import assess
from aihpra.assurance import RULES
from aihpra.collect import Capture
from scripts import independent_review as review
from scripts.independent_review import PARSER_FIELDS, require

CONTROLS = {
    "tls",
    "hsts",
    "csp",
    "framing",
    "referrer",
    "nosniff",
    "cookies",
    "mixed",
    "integrity",
}
HEADERS = {
    "content-type",
    "strict-transport-security",
    "content-security-policy",
    "content-security-policy-report-only",
    "x-frame-options",
    "referrer-policy",
    "x-content-type-options",
    "set-cookie",
}
COOKIE = re.compile(
    r"cookie[0-9]+=REDACTED(?:;\s*(?:Secure|HttpOnly|SameSite=(?:Lax|Strict|None)|Path=/))*",
    re.IGNORECASE,
)
TASK_FIELDS = [
    "participant",
    "condition",
    "browser_os",
    "task",
    "attempt",
    "completion",
    "decision",
    "seconds",
    "prompts",
    "confusing_step",
    "barrier_id",
    "fix_version",
    "retest_outcome",
]
CONDITIONS = ("standard", "keyboard", "voiceover")
TASKS = ("original", "repair", "missing")
VALUES = ("present", "missing", "unknown")


def checked_response(raw, original):
    require(
        set(raw) == {"caseId", "scheme", "status", "complete", "headers", "body"},
        "Invalid response fixture fields.",
    )
    claim = original["trace"]["claim"]
    require(
        original.get("claimProvenance") == "natural"
        and claim["scope"] == "response"
        and claim["control"] in CONTROLS,
        "Replay a natural response-scoped case for a supported control.",
    )
    sources = [
        a
        for a in original["artifacts"]
        if (a["capture"], a["route"]) == (claim["capture"], claim["route"])
    ]
    require(
        bool(sources)
        and type(raw["status"]) is int
        and type(raw["complete"]) is bool
        and all(
            (raw["status"], raw["complete"]) == (a["status"], a["complete"])
            for a in sources
        ),
        "Response status and completeness must match the frozen capture.",
    )
    require(
        raw["scheme"] in ("http", "https")
        and isinstance(raw["body"], str)
        and len(raw["body"].encode()) <= 262144
        and not review.SENSITIVE.search(raw["body"]),
        "Redact response markup and use a bounded HTTP(S) fixture.",
    )
    headers = raw["headers"]
    require(
        isinstance(headers, list) and len(headers) <= 64,
        "Supply an ordered list of public response fields.",
    )
    for pair in headers:
        require(
            isinstance(pair, list)
            and len(pair) == 2
            and all(isinstance(v, str) for v in pair),
            "Invalid response field.",
        )
        name, value = pair
        require(
            name.lower() in HEADERS
            and len(value) <= 4096
            and not re.search(r"[\r\n\x00]", value)
            and not review.SENSITIVE.search(value),
            "Remove sensitive fields or values and check redaction.",
        )
        if name.lower() == "set-cookie":
            require(
                COOKIE.fullmatch(value),
                "Replace cookie names and values with cookie1=REDACTED and retain relevant flags.",
            )
    return {k: v for k, v in raw.items() if k != "caseId"}


def prepare_parser(parent, source, dest):
    require(
        review.read(parent / "commitment.json").get("schema") in {"field/2", "field/3"},
        "Use a consented field/2 or field/3 cohort.",
    )
    require(
        not any(
            (parent / name).exists()
            for name in ("sealed-A.json", "sealed-B.json", "adjudicated.json")
        ),
        "Freeze the parser study before claim-review ratings or results.",
    )
    parents = review.roster(parent)
    by_id = {r["id"]: r for r in parents}
    supplied = review.read(source)
    require(
        isinstance(supplied, list) and supplied,
        "Supply the consented redacted response fixtures.",
    )
    rows = []
    observations = set()
    capture_digests = {}
    for raw in supplied:
        require(
            isinstance(raw, dict)
            and isinstance(raw.get("caseId"), str)
            and raw["caseId"] in by_id,
            "Unknown source case.",
        )
        row = by_id[raw["caseId"]]
        response = checked_response(raw, row)
        claim = row["trace"]["claim"]
        subject = (row["app"], claim["capture"], claim["route"])
        key = (*subject, claim["control"])
        require(
            key not in observations,
            "Duplicate designated control on the same response.",
        )
        observations.add(key)
        checksum = review.digest(response)
        require(
            capture_digests.setdefault(subject, checksum) == checksum,
            "Conflicting versions of the same response.",
        )
        rows.append(
            {
                "id": "P-" + review.digest([row["id"], checksum])[:16],
                "sourceId": row["id"],
                "app": row["app"],
                "split": row["split"],
                "control": claim["control"],
                "response": response,
            }
        )
    require(
        any(r["split"] == "test" for r in rows),
        "At least one consented held-out response is required.",
    )
    rows.sort(key=lambda r: r["id"])
    dest.mkdir(parents=True, mode=0o700, exist_ok=False)
    review.save(dest / "roster.json", rows)
    review.save(
        dest / "commitment.json",
        {
            "schema": "parser/1",
            "external": review.read(parent / "commitment.json").get("external", False),
            "rosterSha256": review.digest(rows),
            "parentSha256": review.digest(parents),
            "eligibleNaturalTestCases": sum(
                r["split"] == "test"
                and r.get("claimProvenance") == "natural"
                and r["trace"]["claim"]["scope"] == "response"
                and r["trace"]["claim"]["control"] in CONTROLS
                for r in parents
            ),
        },
    )
    for seat in ("A", "B"):
        folder = dest / seat
        folder.mkdir()
        ordered = sorted(rows, key=lambda r: review.digest([seat, r["id"]]))
        review.save(
            folder / "cases.json",
            [{k: r[k] for k in ("id", "control", "response")} for r in ordered],
        )
        review.sheet(
            folder / "labels.csv", [{"id": r["id"]} for r in ordered], PARSER_FIELDS
        )


def score_parser(dest, adjudicator):
    require(
        review.TOKEN.fullmatch(adjudicator) and review.parser_wave(dest),
        "Use a parser pack and an adjudicator code.",
    )
    rows, a, b = review.paired(dest)
    review.check_adjudicator(dest, adjudicator)
    resolutions = review.load_labels(dest / "adjudication.csv", parser=True)
    require(
        set(resolutions) == set(review.disputed(a, b, ("evidence_value",))),
        "Resolve every parser disagreement first.",
    )
    gold = {**a, **resolutions}
    lock = {
        "adjudicator": adjudicator,
        "rosterSha256": review.digest(rows),
        "labels": gold,
    }
    review.save_matching(dest / "adjudicated.json", lock)
    held = [r for r in rows if r["split"] == "test"]
    comparisons = []
    for row in held:
        item = row["response"]
        origin = item["scheme"] + "://app.example"
        capture = Capture(
            origin,
            item["status"],
            item["headers"],
            item["body"],
            item["complete"],
            0,
            origin + "/",
        )
        check = next(
            c for c in assess(capture, "sample")["checks"] if c["id"] == row["control"]
        )
        comparisons.append(
            {
                "id": row["id"],
                "app": row["app"],
                "control": row["control"],
                "expected": gold[row["id"]]["evidence_value"],
                "observed": check["trace"]["evidence"][0]["value"],
            }
        )
    counts = Counter((r["expected"], r["observed"]) for r in comparisons)
    review.save_matching(
        dest / "parser-results.json",
        {
            "schema": "parser-results/1",
            "rules": RULES,
            "labelSha256": review.digest(lock),
            "scope": "redacted response parser only",
            "eligibleNaturalTestCases": review.read(dest / "commitment.json")[
                "eligibleNaturalTestCases"
            ],
            "heldOutCases": len(held),
            "heldOutApps": len({r["app"] for r in held}),
            "correct": sum(counts[v, v] for v in VALUES),
            "confusion": {g: {p: counts[g, p] for p in VALUES} for g in VALUES},
            "cases": comparisons,
        },
    )


def initialize(folder):
    folder.mkdir(parents=True, mode=0o700, exist_ok=True)
    (folder / "consents").mkdir(mode=0o700, exist_ok=True)
    for name in ("intake.json", "responses.json", "development.json"):
        try:
            review.save(folder / name, [])
        except FileExistsError:
            pass
    try:
        review.sheet(folder / "usability.csv", [], TASK_FIELDS)
    except FileExistsError:
        pass


def joint_endpoint(rows):
    attempted = [r for r in rows if r["completion"] != "not-attempted"]

    def people(task, correct=False):
        return {
            r["participant"]
            for r in attempted
            if r["task"] == task
            and (
                not correct
                or (r["completion"] == "independent" and r["decision"] == "correct")
            )
        }

    return {
        "observedParticipants": len({r["participant"] for r in attempted}),
        "attemptedBoth": len(people("repair") & people("missing")),
        "independentlyCorrectBoth": len(
            people("repair", True) & people("missing", True)
        ),
    }


def task_counts(rows):
    attempted = [r for r in rows if r["completion"] != "not-attempted"]
    decisions = [r for r in attempted if r["decision"] != "none"]
    times = [
        float(r["seconds"])
        for r in attempted
        if r["completion"] in ("independent", "assisted") and r["seconds"]
    ]
    return {
        "scheduled": len(rows),
        "attempted": len(attempted),
        "participants": len({r["participant"] for r in attempted}),
        "decisions": len(decisions),
        "wrongDecisions": sum(r["decision"] == "incorrect" for r in decisions),
        "noDecision": len(attempted) - len(decisions),
        "assisted": sum(r["completion"] == "assisted" for r in attempted),
        "abandoned": sum(r["completion"] == "abandoned" for r in attempted),
        "independentCompletions": sum(
            r["completion"] == "independent" for r in attempted
        ),
        "independentlyCorrect": sum(
            r["completion"] == "independent" and r["decision"] == "correct"
            for r in attempted
        ),
        "timedCompletions": len(times),
        "medianSeconds": statistics.median(times) if times else None,
    }


def usability(path):
    with path.open(newline="", encoding="utf-8-sig") as f:
        records = csv.DictReader(f)
        require(
            records.fieldnames == TASK_FIELDS,
            "Use the distribution's usability CSV columns.",
        )
        rows = list(records)
    keys = set()
    for r in rows:
        require(
            set(r) == set(TASK_FIELDS) and all(isinstance(v, str) for v in r.values()),
            "Malformed usability row.",
        )
        require(
            review.TOKEN.fullmatch(r["participant"])
            and r["condition"] in CONDITIONS
            and r["task"] in TASKS
            and r["browser_os"].strip(),
            "Record a pseudonym, browser/OS, defined condition and task.",
        )
        require(
            r["attempt"].isascii()
            and r["attempt"].isdigit()
            and 1 <= int(r["attempt"]) <= 100,
            "Use a positive attempt number.",
        )
        require(
            r["completion"] in ("independent", "assisted", "abandoned", "not-attempted")
            and r["decision"] in ("correct", "incorrect", "none"),
            "Unknown completion or decision.",
        )
        require(
            r["prompts"].isascii() and r["prompts"].isdigit(),
            "Record a nonnegative count of task-specific prompts.",
        )
        require(
            r["completion"] != "independent" or int(r["prompts"]) == 0,
            "An independent completion cannot have task-specific prompts.",
        )
        require(
            r["completion"] != "assisted" or int(r["prompts"]) > 0,
            "Record the assistance given.",
        )
        require(
            not r["seconds"]
            or (math.isfinite(float(r["seconds"])) and float(r["seconds"]) >= 0),
            "Invalid task time.",
        )
        require(
            r["completion"] != "not-attempted"
            or (
                r["decision"] == "none" and not r["seconds"] and int(r["prompts"]) == 0
            ),
            "Invalid nonattempt.",
        )
        key = (r["participant"], r["condition"], r["task"], int(r["attempt"]))
        require(key not in keys, "Duplicate participant/task/condition/attempt.")
        keys.add(key)
        if key[-1] > 1:
            require(
                r["fix_version"].strip(), "Identify the version tested on a repeat."
            )
    require(
        all(n == 1 or (p, c, t, n - 1) in keys for p, c, t, n in keys),
        "Retests require a preceding attempt.",
    )
    first = [r for r in rows if int(r["attempt"]) == 1]
    retest = [r for r in rows if int(r["attempt"]) > 1]
    return {
        "schema": "usability/1",
        "participantCount": len(
            {r["participant"] for r in rows if r["completion"] != "not-attempted"}
        ),
        "repairAndMissing": {
            m: joint_endpoint([r for r in first if r["condition"] == m])
            for m in CONDITIONS
        },
        "firstAttempts": {
            m: task_counts([r for r in first if r["condition"] == m])
            for m in CONDITIONS
        },
        "retests": {
            m: task_counts([r for r in retest if r["condition"] == m])
            for m in CONDITIONS
        },
        "firstByTask": {
            m: {
                t: task_counts(
                    [r for r in first if r["condition"] == m and r["task"] == t]
                )
                for t in TASKS
            }
            for m in CONDITIONS
        },
    }


def fraction(n, total):
    return f"{n}/{total}" if total else "undefined (n=0)"


def field_report(wave, parser=None, observations=None):
    rows, labels_a, labels_b = review.paired(wave)
    require(not review.parser_wave(wave), "Choose the completed claim-review pack.")
    lock = review.read(wave / "adjudicated.json")
    release = review.read(wave / "release-study-v2.json")
    signature = review.digest(lock)
    require(
        lock["rosterSha256"] == review.digest(rows)
        and release["labelSha256"] == signature,
        "Claim results do not match the adjudicated cohort.",
    )
    held = [r for r in rows if r["split"] == "test"]
    require(
        {r["id"] for r in held} == {r["id"] for r in release["cases"]}
        and len(held) == len(release["cases"]),
        "Held-out case IDs differ from the scored release cases.",
    )
    by_id = {r["id"]: r for r in held}
    for case in release["cases"]:
        source = by_id[case["id"]]
        require(case["app"] == source["app"]
                and case["claimProvenance"] == source.get("claimProvenance", "unclassified")
                and case["claimValue"] == source["trace"]["claim"]["value"]
                and case["goldRelease"] == lock["labels"][case["id"]]["release"],
                "Scored cases differ from the locked reference.")
    replayed = review.release_study(release["cases"])
    require(replayed["cases"] == release["cases"], "Release decision changed.")
    strata = replayed["strata"]
    require(
        strata == release["strata"], "Release totals differ from the paired decisions."
    )
    lines = [
        "# Independent field assessment",
        "",
        f"{len(held)} held-out claim cases from {len({r['app'] for r in held})} applications. Rules {release['rules']}; verifier {release['verifier']}.",
        "",
        "## Independent ratings before adjudication",
        "",
        "| Held-out dimension | Agreement | Cohen’s kappa |",
        "|---|---:|---:|",
    ]
    for key in (*review.DOMAINS, "faults"):
        ratings = [
            [str(labels[r["id"]][key]) for r in held] for labels in (labels_a, labels_b)
        ]
        stat = review.agreement(*ratings)
        kappa = f"{stat['kappa']:.3f}" if stat["kappa"] is not None else "undefined"
        lines.append(f"| {key} | {fraction(stat['agreed'], stat['n'])} | {kappa} |")
    if review.read(wave / "commitment.json").get("external"):
        lines += ["", "## Ordinary claims only", "",
                  "Exploratory 95% intervals from 2,000 application resamples. "
                  "One owner and one family per application. Small samples can give misleadingly narrow intervals.", ""]
        for key, bounds in review.paired_intervals(release["cases"], labels_a, labels_b).items():
            value = f"{bounds[0]:.3f} to {bounds[1]:.3f}" if bounds else "fewer than two eligible applications"
            lines.append(f"- {key}: {value}")
    result_name = (
        "test-results-v2.json"
        if review.read(wave / "commitment.json").get("schema") == "field/1"
        else "test-results.json"
    )
    paired_results = review.read(wave / result_name)
    require(
        paired_results["labelSha256"] == signature,
        "Verifier results use a different reference.",
    )
    lines += [
        "",
        "## Four methods on the same held-out cases",
        "",
        "| Method | Unsupported accepted | Supported retained | Abstained / available | Unavailable / all | Correct judgments | Exact fault sets |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for method in ("citation-match", "starting-release", "structured", "nli-only"):
        measured = [r for r in paired_results["cases"] if r["method"] == method]
        require(
            len(measured) == len(held)
            and {r["id"] for r in measured} == {r["id"] for r in held},
            "A comparison method has a different case set.",
        )
        totals = review.metrics(measured)
        require(
            totals == paired_results["methods"][method],
            "Verifier totals differ from the per-case decisions.",
        )
        n = totals["cases"]
        cells = [
            method,
            fraction(totals["unsupportedAccepted"], totals["unsupportedDenominator"]),
            fraction(totals["supportedRetained"], totals["supportedDenominator"]),
            fraction(totals["abstained"], n - totals["unavailable"]),
            fraction(totals["unavailable"], n),
            fraction(totals["judgmentsCorrect"], n),
            fraction(totals["exactFaults"], totals["faultDenominator"])
            if totals["faultDenominator"]
            else "not emitted",
        ]
        lines.append("| " + " | ".join(cells) + " |")
    lines += [
        "",
        "## Paired release decisions",
        "",
        "| Cohort | Policy | Incorrect / released | Correct retained / correct eligible | Abstained / eligible |",
        "|---|---|---:|---:|---:|",
    ]
    for kind in ("natural", "altered", "unclassified"):
        group = strata[kind]
        for policy in ("ungated", "gated"):
            s = group[policy]
            lines.append(
                f"| {kind} | {policy} | {fraction(s['incorrectReleases'], s['released'])} | {fraction(s['correctRetained'], group['correctEligible'])} | {fraction(s['abstentions'], group['eligible'])} |"
            )
    lines += [
        "",
        "Cases are paired within each stratum. Counts are descriptive; multiple cases may come from one application.",
        "",
        "## Response parser",
        "",
    ]
    if parser:
        commitment = review.read(parser / "commitment.json")
        result = review.read(parser / "parser-results.json")
        require(
            commitment["parentSha256"] == review.digest(rows)
            and result["labelSha256"]
            == review.digest(review.read(parser / "adjudicated.json")),
            "Parser results belong to a different cohort or reference.",
        )
        lines.append(
            f"Exact designated values: {fraction(result['correct'], result['heldOutCases'])} across {result['heldOutApps']} held-out applications. Reviewed fixtures: {result['heldOutCases']} of {result['eligibleNaturalTestCases']} eligible natural held-out claim cases."
        )
        lines.append(
            "The unit is one designated control on a redacted fixture. Live collection and behavior outside that response were not measured."
        )
    else:
        lines.append("Pending. No independently scored parser pack supplied.")
    lines += ["", "## Developer tasks", ""]
    if observations:
        stats = usability(observations)
        lines += [
            f"{stats['participantCount']} participants attempted at least one task.",
            "",
            "| Condition | Independently correct on repair and 404 / attempted both | Wrong decisions / decisions | Assisted / attempted | Retest attempts |",
            "|---|---:|---:|---:|---:|",
        ]
        for cond, j in stats["repairAndMissing"].items():
            first = stats["firstAttempts"][cond]
            lines.append(
                f"| {cond} | {fraction(j['independentlyCorrectBoth'], j['attemptedBoth'])} | {fraction(first['wrongDecisions'], first['decisions'])} | {fraction(first['assisted'], first['attempted'])} | {stats['retests'][cond]['attempted']} |"
            )
    else:
        lines.append("Pending. No participant task observations supplied.")
    lines += [
        "",
        "Participant responses, identifiers and excerpts stay in the private study directory. Check the cohort’s publication permissions before sharing this aggregate.",
        "",
    ]
    return "\n".join(lines)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="command", required=True)
    sub.add_parser("init")
    m = sub.add_parser("prepare-parser")
    m.add_argument("claim_pack", type=Path)
    m.add_argument("response_fixtures", type=Path)
    m.add_argument("parser_pack", type=Path)
    m.add_argument(
        "--owner-consent-and-redaction-checked", action="store_true", required=True
    )
    m = sub.add_parser("score-parser")
    m.add_argument("parser_pack", type=Path)
    m.add_argument("adjudicator")
    m = sub.add_parser("usability")
    m.add_argument("observations", type=Path)
    m.add_argument("output", type=Path)
    m = sub.add_parser("report")
    m.add_argument("claim_pack", type=Path)
    m.add_argument("output", type=Path)
    m.add_argument("--parser-pack", type=Path)
    m.add_argument("--observations", type=Path)
    args = p.parse_args()
    if args.command == "report":
        content = field_report(args.claim_pack, args.parser_pack, args.observations)
        try:
            with review.new_study_file(args.output) as f:
                f.write(content)
        except FileExistsError:
            require(
                args.output.read_text() == content,
                "Choose a new report filename for updated measurements.",
            )
    elif args.command == "init":
        initialize(Path.cwd())
    elif args.command == "prepare-parser":
        prepare_parser(args.claim_pack, args.response_fixtures, args.parser_pack)
    elif args.command == "score-parser":
        score_parser(args.parser_pack, args.adjudicator)
    else:
        review.save_matching(args.output, usability(args.observations))


if __name__ == "__main__":
    main()
