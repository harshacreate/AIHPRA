"""Versioned evidence records and comparisons. Only derived, bounded facts leave the collector."""

from __future__ import annotations

import hashlib
import hmac
import json
import secrets
from typing import Literal, TypedDict
from urllib.parse import urlsplit

SCHEMA = "assurance/2"
RULES = "http-controls/3.1"
VERIFIER = "halluscope/3.1"
COLLECTOR = "public-get/2"
CORPUS = "controls/3"
FALLBACK_KEY = secrets.token_bytes(32)
ASVS = {
    "csp": "3.4.3",
    "framing": "3.4.6",
    "nosniff": "3.4.4",
    "referrer": "3.4.5",
    "hsts": "3.4.1",
    "cookies": "3.3.1",
    "integrity": "3.6.1",
}
IMPACTS = {
    "tls": "Plain HTTP may expose response contents to a network observer.",
    "hsts": "Without an effective saved HSTS policy, some initial HTTP navigations may remain possible.",
    "csp": "Without an enforcing resource policy, the browser has fewer restrictions on unexpected script sources.",
    "framing": "External embedding may expose interactive content to unwanted framing.",
    "nosniff": "Some subresources with mismatched MIME types may be interpreted unexpectedly.",
    "referrer": "Outbound navigation may disclose more referring URL information than intended.",
    "cookies": "A cookie without Secure may be transmitted over HTTP if other conditions allow it.",
    "mixed": "Insecure resources can be blocked, upgraded or exposed in transit, depending on the browser.",
    "integrity": "A changed external resource may load without a verified content digest.",
}
WEAKNESSES = {
    "cookies": "CWE-614 (only if the cookie is sensitive)",
    "tls": "CWE-319 (only if sensitive data is transmitted)",
}


class Snapshot(TypedDict):
    schema: str
    id: str
    time: str
    context: dict
    observations: dict


class Observation(TypedDict):
    id: str
    control: str
    value: Literal["present", "missing", "unknown"]
    scope: str
    summary: str


class Proposal(TypedDict):
    id: str
    control: str
    observations: list[str]
    assumption: str
    change: str
    expected: str
    verify: str
    state: str


def identifier(prefix, *parts):
    encoded = json.dumps(parts, sort_keys=True, separators=(",", ":")).encode()
    return prefix + "-" + hashlib.sha256(encoded).hexdigest()[:24]


def route_key(url, key=None):
    """Opaque per-installation pseudonym. Keep query values and private paths out of reports."""
    p = urlsplit(url)
    identity = [p.scheme.lower(), p.netloc.lower(), p.path or "/", p.query]
    return hmac.new(
        key or FALLBACK_KEY, json.dumps(identity).encode(), "sha256"
    ).hexdigest()[:24]


def enrich(report, cap, settings=None, key=None):
    from .halluscope import DOCS, audit

    locator = route_key(cap.final_url or cap.origin, key)
    media = next(
        (
            v.partition(";")[0].strip().lower()
            for k, v in cap.headers
            if k.lower() == "content-type"
        ),
        "",
    )
    media_type = media
    media = (
        media
        if media
        in {
            "text/html",
            "application/xhtml+xml",
            "application/json",
            "text/plain",
            "text/css",
            "application/javascript",
        }
        else "other"
    )
    context = {
        "origin": cap.origin,
        "routeKey": locator,
        "status": cap.status,
        "media": media,
        "complete": cap.complete,
        "authentication": "anonymous",
        "scope": "response",
        "mode": report["mode"],
        "collector": COLLECTOR,
        "rules": RULES,
        "corpus": CORPUS,
        "verifier": VERIFIER,
        "model": "structured-only",
        "settings": settings or {"mode": "single", "bodyBytes": 262144},
    }
    if media == "other" and media_type:
        context["mediaKey"] = hmac.new(
            key or FALLBACK_KEY, ("media:" + media_type).encode(), "sha256"
        ).hexdigest()[:24]
    capture_id = identifier("CAP", report["id"], locator)
    report.update(
        schema=SCHEMA,
        context=context,
        versions={
            "schema": SCHEMA,
            "collector": COLLECTOR,
            "rules": RULES,
            "corpus": CORPUS,
        },
        captureId=capture_id,
    )
    nodes = {
        report["id"]: {"id": report["id"], "type": "assessment"},
        capture_id: {
            "id": capture_id,
            "type": "capture",
            "context": context,
            "time": report["time"],
        },
    }
    edges = []

    def link(a, b, relation):
        edges.append({"from": a, "to": b, "relation": relation})

    link(report["id"], capture_id, "contains")
    for c in report["checks"]:
        control = c["id"]
        item: Observation = c["trace"]["evidence"][0]
        obs = identifier("OBS", capture_id, control)
        item.update(id=obs, route=locator, capture=capture_id, kind="observation")
        c["trace"]["schema"] = "trace/2"
        claim = c["trace"]["claim"]
        claim.update(citation=obs, route=locator, capture=capture_id)
        cite_ids = c["trace"]["retrieved"]
        finding = identifier("F", capture_id, control)
        claim_id = identifier("C", finding)
        judgment = identifier("J", claim_id, RULES)
        proposal = identifier("P", finding)
        coverage = "assessed"
        if c["status"] == "unassessed":
            coverage = "unassessed"
            if (
                "no cookies" in c["observation"].lower()
                or "not identified as html" in c["observation"].lower()
                or control == "integrity"
                and cap.complete
                and c["observation"].startswith("0 external")
            ):
                coverage = "inapplicable"
        item["coverage"] = coverage
        c["audit"] = audit(c["trace"])
        c.update(
            findingId=finding,
            controlKey=identifier("RULE", RULES, control),
            claimId=claim_id,
            observationIds=[obs],
            coverage=coverage,
            severity=None,
            calibratedConfidence=None,
            disposition="open" if c["status"] == "review" else "unreviewed",
            mapping={
                "asvs": "v5.0.0-" + ASVS[control] if control in ASVS else None,
                "coverage": "partial"
                if control in ASVS and coverage == "assessed"
                else coverage
                if control in ASVS
                else "unmapped",
                "cwe": WEAKNESSES.get(control),
                "wstg": {"hsts": "WSTG-v42-CONF-07", "cookies": "WSTG-v42-SESS-02"}.get(
                    control
                ),
            },
            conflictingEvidence=c["audit"]["conflictingIds"],
        )
        change: Proposal = {
            "id": proposal,
            "control": control,
            "observations": [obs],
            "assumption": "The operator controls the response-generating layer.",
            "change": c["action"],
            "stack": "Response-generating application, static host or reverse proxy",
            "possibleImpact": IMPACTS[control],
            "expected": "The same response-level check observes the intended value.",
            "verify": "Capture the same route, status, media type and authentication context after reviewing the change.",
            "state": "proposed" if c["status"] == "review" else "inapplicable",
        }
        c["proposal"] = change
        if report["mode"] == "sample" and control == "csp" and c["status"] == "review":
            change["change"] = (
                "In the Atlas fixture, add the response field Content-Security-Policy: default-src 'self'. Review the external script dependency before using this policy in a real release."
            )
        for uid, kind, fields in [
            (finding, "finding", {"control": control}),
            (claim_id, "claim", claim),
            (obs, "observation", item),
            (judgment, "judgment", c["audit"]),
            (proposal, "proposal", c["proposal"]),
        ]:
            nodes[uid] = {**fields, "id": uid, "type": kind}
        link(capture_id, obs, "contains")
        link(report["id"], finding, "contains")
        link(finding, claim_id, "interprets")
        link(claim_id, obs, "cites")
        link(judgment, claim_id, "verifies")
        link(proposal, finding, "proposes")
        for ref in cite_ids:
            rid = "REF-" + ref
            nodes[rid] = {
                "id": rid,
                "type": "guidance",
                "url": DOCS[ref]["source"],
                "version": CORPUS,
                "text": DOCS[ref]["passage"],
            }
            link(claim_id, rid, "references")
    report["graph"] = {"nodes": list(nodes.values()), "edges": edges}
    report["releaseManifest"] = {
        "verifier": VERIFIER,
        "released": [
            c["claimId"] for c in report["checks"] if c["audit"]["release"] == "release"
        ],
        "withheld": [
            c["claimId"]
            for c in report["checks"]
            if c["audit"]["release"] == "withhold"
        ],
    }
    report["coverageManifest"] = {
        "captures": [capture_id],
        "controls": {c["id"]: c["coverage"] for c in report["checks"]},
        "observedWorkers": report["agents"],
        "unassessed": ["authenticated roles", "client-side execution", "other routes"],
        "limitations": [
            "A response describes one capture. Upstream CDN and middleware behavior can differ from source configuration."
        ],
        "cors": {
            "declarationObserved": any(
                k.lower() == "access-control-allow-origin" for k, _ in cap.headers
            ),
            "enforcement": "unassessed",
        },
        "disclosure": {
            "serverHeaderObserved": any(k.lower() == "server" for k, _ in cap.headers),
            "interpretation": "Presence only. Product identity and vulnerability status unassessed.",
        },
    }
    report["evidenceManifest"] = evidence_manifest(report)
    validate_report(report)
    return report


def evidence_manifest(report):
    def digest(value):
        return hashlib.sha256(
            json.dumps(value, sort_keys=True, separators=(",", ":")).encode()
        ).hexdigest()

    facts = {}
    for c in report["checks"]:
        for e in c["trace"]["evidence"]:
            facts[e["id"]] = digest(e)
    return {
        "schema": "evidence-digests/1",
        "observations": facts,
        "contextSha256": digest(report["context"]),
        "versionsSha256": digest(report["versions"]),
    }


def validate_report(report):
    from .halluscope import validate_trace, audit

    if report.get("schema") != SCHEMA:
        raise ValueError("Unsupported assessment schema.")
    nodes = report["graph"]["nodes"]
    ids = {n["id"] for n in nodes}
    if len(ids) != len(nodes) or any(
        e["from"] not in ids or e["to"] not in ids for e in report["graph"]["edges"]
    ):
        raise ValueError("Evidence graph contains an ambiguous or missing identifier.")
    if report.get("version") == "2.1" or "evidenceManifest" in report:
        if evidence_manifest(report) != report.get("evidenceManifest"):
            raise ValueError("Redacted evidence or context differs from its manifest.")
        graph_observations = {
            n["id"]: {k: v for k, v in n.items() if k != "type"}
            for n in nodes
            if n["type"] == "observation"
        }
        edges = {(v["from"], v["to"], v["relation"]) for v in report["graph"]["edges"]}
        graph = {n["id"]: n for n in nodes}
        expected_release = {"released": [], "withheld": []}
        for c in report["checks"]:
            trace = c["trace"]
            if not validate_trace(trace):
                raise ValueError("Malformed finding trace.")
            claim = trace["claim"]
            if graph.get(c["claimId"]) != {
                **claim,
                "id": c["claimId"],
                "type": "claim",
            }:
                raise ValueError("Claim record and finding disagree.")
            replayed = audit(trace)
            if any(c["audit"].get(k) != replayed[k] for k in ("judgment", "release")):
                raise ValueError("Evidence does not support the recorded judgment.")
            expected_release[
                "released" if replayed["release"] == "release" else "withheld"
            ].append(c["claimId"])
            evidence = trace["evidence"]
            if len(evidence) != 1:
                raise ValueError(
                    "A response finding requires one captured observation."
                )
            e = evidence[0]
            if (
                c["observationIds"] != [e["id"]]
                or c["id"] != e["control"]
                or c["trace"]["claim"]["citation"] != e["id"]
                or c["trace"]["claim"]["control"] != c["id"]
                or (c["claimId"], e["id"], "cites") not in edges
                or (c["findingId"], c["claimId"], "interprets") not in edges
                or (report["captureId"], e["id"], "contains") not in edges
            ):
                raise ValueError(
                    "Finding, claim and captured observation must resolve to the same evidence."
                )
            if (
                graph_observations.get(e["id"]) != e
                or e["summary"] != c["observation"]
                or e["coverage"] != c["coverage"]
                or c["status"]
                != {
                    "unknown": "unassessed",
                    "present": "observed",
                    "missing": "review",
                }[e["value"]]
            ):
                raise ValueError("Observation, ledger and graph disagree.")
        if any(
            sorted(report.get("releaseManifest", {}).get(k, [])) != sorted(v)
            for k, v in expected_release.items()
        ):
            raise ValueError("Release manifest and claim decisions disagree.")
    for finding in report["checks"]:
        if (
            not validate_trace(finding["trace"])
            or finding["findingId"] not in ids
            or not set(finding["observationIds"]) <= ids
            or finding["claimId"] not in ids
        ):
            raise ValueError(
                "A finding does not resolve to a valid claim and observations."
            )


def snapshot(report) -> Snapshot:
    if report.get("schema") != SCHEMA:
        raise ValueError("This snapshot requires assurance/2. Capture the route again.")
    validate_report(report)
    return {
        "schema": SCHEMA,
        "id": report["id"],
        "time": report["time"],
        "context": report["context"],
        "observations": {
            c["id"]: {
                "id": c["observationIds"][0],
                "status": c["status"],
                "summary": c["observation"],
                "coverage": c["coverage"],
                "trace": c["trace"],
            }
            for c in report["checks"]
        },
    }


def compare(before: Snapshot, after: Snapshot):
    if before.get("schema") != SCHEMA or after.get("schema") != SCHEMA:
        raise ValueError("Incompatible snapshot schema. Capture a new baseline.")
    a, b = before["context"], after["context"]
    reasons = [
        name for name in sorted(a.keys() | b.keys()) if a.get(name) != b.get(name)
    ]
    if any(c.get("media") == "other" and not c.get("mediaKey") for c in (a, b)):
        reasons.append("unresolved media type")
    if not (200 <= b["status"] < 300 and 200 <= a["status"] < 300):
        reasons.append("non-success response")
    states = []
    for control in sorted(before["observations"].keys() | after["observations"].keys()):
        x = before["observations"].get(control)
        y = after["observations"].get(control)
        if reasons:
            state = "incomparable"
        elif not y or y["coverage"] != "assessed":
            state = "unassessed"
        elif not x:
            state = "new"
        elif x["coverage"] != "assessed":
            state = "unassessed"
        elif x["status"] == y["status"]:
            state = "persistent" if y["status"] == "review" else "unchanged"
        elif y["status"] == "observed":
            state = "improved"
        else:
            state = "regressed"
        states.append({"control": control, "state": state, "before": x, "after": y})
    return {
        "schema": SCHEMA,
        "id": identifier("CMP", before["id"], after["id"]),
        "prior": before["id"],
        "current": after["id"],
        "beforeCapture": {"time": before["time"], "context": a},
        "afterCapture": {"time": after["time"], "context": b},
        "compatible": not reasons,
        "reasons": reasons,
        "changes": states,
    }
