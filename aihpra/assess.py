"""Five independent agents consume one immutable-in-practice response snapshot."""

import re
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from html.parser import HTMLParser
from typing import NamedTuple
from urllib.parse import urljoin, urlsplit
from .collect import Capture
from .halluscope import DOCS, audit, retrieve


def values(cap, name):
    return [v.strip() for k, v in cap.headers if k.lower() == name]


def document(cap):
    media = values(cap, "content-type")
    return bool(
        media
        and media[0].lower().split(";")[0].strip()
        in ("text/html", "application/xhtml+xml")
    )


class ControlFact(NamedTuple):
    control: str
    value: str
    summary: str
    truncated: bool


def fact(key, present, text, *, truncated=False):
    return ControlFact(
        key,
        "unknown" if present is None else ("present" if present else "missing"),
        text,
        truncated,
    )


def transport(cap):
    tls = cap.origin.startswith("https:")
    hsts = values(cap, "strict-transport-security")
    ages = (
        re.findall(r"(?:^|;)\s*max-age\s*=\s*\"?([0-9]+)\"?\s*(?=;|$)", hsts[0], re.I)
        if hsts
        else []
    )
    positive = bool(
        len(ages) == 1
        and "," not in hsts[0]
        and len(ages[0]) <= 15
        and int(ages[0]) >= 31536000
    )
    return [
        fact(
            "tls",
            tls,
            "Final response used " + ("verified HTTPS." if tls else "plain HTTP."),
        ),
        fact(
            "hsts",
            positive if tls else None,
            (
                "The first HSTS field declared a lifetime of at least 365 days."
                if positive
                else "The first HSTS field omitted a valid lifetime of at least 365 days."
            )
            if tls
            else "HSTS is evaluated on HTTPS responses.",
        ),
    ]


def policy(cap):
    if not document(cap):
        return [
            fact(k, None, "The response was not identified as HTML.")
            for k in ("csp", "framing")
        ]
    policies = values(cap, "content-security-policy")
    ancestors = []
    for header in policies:
        for serialized in header.split(","):
            for directive in serialized.split(";"):
                tokens = directive.strip().split()
                if tokens and tokens[0].lower() == "frame-ancestors":
                    ancestors.append(tokens[1:])
                    break

    # Intersection of enforced policies. An explicit ancestor directive overrides XFO.
    def restriction(tokens):
        if "*" in tokens:
            return False
        if (
            not tokens
            or tokens == ["'none'"]
            or all(
                token == "'self'"
                or re.fullmatch(r"https?://[\w.-]+(?::[0-9]+)?", token)
                for token in tokens
            )
        ):
            return True
        return None

    restrictions = [restriction(tokens) for tokens in ancestors]
    xfo = any(
        v.upper() in ("DENY", "SAMEORIGIN") for v in values(cap, "x-frame-options")
    )
    report_only = len(values(cap, "content-security-policy-report-only"))
    csp = any(policies)
    ambiguous_xfo = len({v.upper() for v in values(cap, "x-frame-options")}) > 1
    frame = (
        (True if True in restrictions else None if None in restrictions else False)
        if ancestors
        else None
        if ambiguous_xfo
        else xfo
    )
    return [
        fact(
            "csp",
            csp,
            f"{len(policies)} enforcing CSP header(s) observed; directive strength requires review."
            if csp
            else f"No enforcing CSP response header was observed. {report_only} report-only field(s).",
        ),
        fact(
            "framing",
            frame,
            "A restrictive embedding declaration was observed."
            if frame
            else "The framing declaration needs manual interpretation."
            if frame is None
            else "The response lacks a recognized restrictive embedding declaration.",
        ),
    ]


def hygiene(cap):
    sniff = "nosniff" in [v.lower() for v in values(cap, "x-content-type-options")]
    tokens = [
        t.strip().lower() for v in values(cap, "referrer-policy") for t in v.split(",")
    ]
    allowed = {
        "no-referrer",
        "same-origin",
        "strict-origin",
        "strict-origin-when-cross-origin",
    }
    known = allowed | {
        "no-referrer-when-downgrade",
        "origin",
        "origin-when-cross-origin",
        "unsafe-url",
    }
    effective = next((v for v in reversed(tokens) if v in known), None)
    ref = effective in allowed
    return [
        fact(
            "nosniff",
            sniff,
            "The nosniff token was observed."
            if sniff
            else "The nosniff token was not observed.",
        ),
        fact(
            "referrer",
            ref,
            f"The last recognized Referrer-Policy token was {effective}."
            if ref
            else "No explicit restrictive Referrer-Policy token was effective in the response fields.",
        ),
    ]


def cookies(cap):
    issued = values(cap, "set-cookie")
    if not issued:
        return [fact("cookies", None, "This response issued no cookies.")]
    missing = sum(
        "secure" not in {attr.strip().lower() for attr in v.split(";")[1:]}
        for v in issued
    )
    scoped = sum(
        any(v.strip().lower().startswith("domain=") for v in row.split(";")[1:])
        for row in issued
    )
    http_only = sum(
        any(v.strip().lower() == "httponly" for v in row.split(";")[1:])
        for row in issued
    )
    return [
        fact(
            "cookies",
            missing == 0,
            f"{len(issued)} Set-Cookie field(s) observed. {missing} lacked the Secure attribute. {scoped} declared Domain; {http_only} declared HttpOnly. Cookie purposes were unavailable.",
        )
    ]


def valid_integrity(metadata):
    import base64

    lengths = {"sha256": 32, "sha384": 48, "sha512": 64}
    for token in metadata.split():
        alg, _, digest = token.partition("-")
        if alg not in lengths or len(digest) > 100:
            continue
        try:
            if len(base64.b64decode(digest, validate=True)) == lengths[alg]:
                return True
        except ValueError:
            continue
    return False


class Resources(HTMLParser):
    def __init__(self, origin):
        super().__init__(convert_charrefs=True)
        self.origin = origin
        self.base = origin + "/"
        self.base_seen = False
        self.http_refs = self.third_party = self.unpinned = 0

    def handle_starttag(self, tag, attrs):
        a = dict((k, v or "") for k, v in attrs)
        if tag == "base" and "href" in a and not self.base_seen:
            self.base_seen = True
            try:
                self.base = urljoin(self.base, a["href"])
            except ValueError:
                pass
        if tag == "link" and "stylesheet" in a.get("rel", "").lower().split():
            resource = a.get("href", "")
        elif tag in ("script", "img", "iframe", "source", "audio", "video"):
            resource = a.get("src", "")
        else:
            return
        if not resource:
            return
        try:
            u = urlsplit(urljoin(self.base, resource))
            external = (
                u.scheme,
                u.hostname,
                u.port or (443 if u.scheme == "https" else 80),
            ) != self.origin_key
        except ValueError:
            return
        self.http_refs += int(u.scheme == "http")
        if tag in ("script", "link") and u.scheme in ("http", "https") and external:
            self.third_party += 1
            self.unpinned += int(not valid_integrity(a.get("integrity", "")))

    @property
    def origin_key(self):
        u = urlsplit(self.origin)
        return u.scheme, u.hostname, u.port or (443 if u.scheme == "https" else 80)


def resources(cap):
    if not document(cap):
        return [
            fact(k, None, "The response was not identified as HTML.")
            for k in ("mixed", "integrity")
        ]
    parser = Resources(cap.origin)
    try:
        parser.feed(cap.body)
        parser.close()
    except (ValueError, AssertionError):
        return [
            fact(k, None, "HTML parsing did not complete.")
            for k in ("mixed", "integrity")
        ]
    secure = cap.origin.startswith("https:")
    mixed = (
        (False if parser.http_refs else (True if cap.complete else None))
        if secure
        else None
    )
    integrity = (
        False
        if parser.unpinned
        else (True if parser.third_party and cap.complete else None)
    )
    coverage = "complete document" if cap.complete else "available prefix"
    return [
        fact(
            "mixed",
            mixed,
            f"{parser.http_refs} HTTP resource reference(s) in the {coverage}."
            if secure
            else "Mixed-content evaluation requires an HTTPS document.",
            truncated=secure and not cap.complete and mixed is None,
        ),
        fact(
            "integrity",
            integrity,
            f"{parser.third_party} external script or stylesheet reference(s) in the {coverage}. {parser.unpinned} lacked a recognized digest.",
            truncated=not cap.complete and integrity is None,
        ),
    ]


AGENTS = [
    ("Transport", transport),
    ("Browser policy", policy),
    ("Response hygiene", hygiene),
    ("Cookie posture", cookies),
    ("Resource integrity", resources),
]
SEVERITY = {
    "tls": "High",
    "mixed": "Moderate",
    "cookies": "Moderate",
    "csp": "Moderate",
    "hsts": "Low",
    "framing": "Low",
    "nosniff": "Low",
    "referrer": "Informational",
    "integrity": "Informational",
}


# Two controlled-language realizations per fact for independent NLI replay.
STATEMENTS = {
    "tls": (
        "The final response used an encrypted HTTPS connection.",
        "The final response was served over plain HTTP.",
    ),
    "hsts": (
        "The first HSTS field met the Studio one-year lifetime policy.",
        "The first HSTS field did not meet the Studio one-year lifetime policy.",
    ),
    "csp": (
        "This response included an enforcing content security policy header.",
        "This response omitted the enforcing content security policy header.",
    ),
    "framing": (
        "The response declared a recognized embedding restriction.",
        "The response lacked a recognized embedding restriction.",
    ),
    "nosniff": (
        "The response contained a nosniff token.",
        "The nosniff token was absent from the response.",
    ),
    "referrer": (
        "The response declared a recognized restrictive referrer policy.",
        "The response did not declare an effective restrictive referrer policy.",
    ),
    "cookies": (
        "All observed cookies carried the Secure attribute.",
        "At least one issued cookie lacked the Secure attribute.",
    ),
    "mixed": (
        "The parsed markup contained no HTTP resource references.",
        "The parsed markup contained an HTTP resource reference.",
    ),
    "integrity": (
        "All observed external scripts and stylesheets declared recognized integrity metadata.",
        "An observed external script or stylesheet lacked recognized integrity metadata.",
    ),
}


def assess(cap, mode="live", settings=None, route_secret=None):
    from .assurance import enrich

    checks, agents = [], []
    with ThreadPoolExecutor(max_workers=len(AGENTS)) as pool:
        jobs = [(name, pool.submit(agent, cap)) for name, agent in AGENTS]
        for name, job in jobs:
            state = "completed"
            try:
                rows = job.result()
            except Exception:
                state = "failed"
                rows = [
                    fact(k, None, "The specialist failed to evaluate this control.")
                    for k, doc in DOCS.items()
                    if doc["agent"] == name
                ]
            if not 200 <= cap.status < 300:
                state = "inapplicable"
                rows = [
                    fact(
                        row.control,
                        None,
                        "The selected route did not return a successful document.",
                    )
                    for row in rows
                ]
            agents.append({"name": name, "controls": len(rows), "state": state})
            for key, value, text, truncated in rows:
                doc = DOCS[key]
                retrieved = retrieve(key + " " + doc["title"])
                evidence = {
                    "id": f"E{len(checks) + 1:02}",
                    "control": key,
                    "value": value,
                    "scope": "response",
                    "summary": text,
                }
                if truncated:
                    evidence["truncated"] = True
                claim = {
                    "control": key,
                    "value": value,
                    "scope": "response",
                    "citation": evidence["id"],
                }
                trace = {
                    "claim": claim,
                    "evidence": [evidence],
                    "retrieved": [d["id"] for d in retrieved],
                }
                status = {
                    "present": "observed",
                    "missing": "review",
                    "unknown": "unassessed",
                }[value]
                checks.append(
                    {
                        "id": key,
                        "agent": name,
                        "title": doc["title"],
                        "status": status,
                        "priority": SEVERITY[key] if status == "review" else None,
                        "statement": STATEMENTS[key][value == "missing"]
                        if value != "unknown"
                        else "The available evidence is insufficient to decide this control.",
                        "observation": text,
                        "context": retrieved[0]["passage"] if retrieved else "",
                        "action": doc["remediation"],
                        "source": doc["source"],
                        "trace": trace,
                        "audit": audit(trace),
                    }
                )
    return enrich(
        {
            "id": "AR-" + uuid.uuid4().hex.upper(),
            "version": "2.1",
            "mode": mode,
            "origin": cap.origin,
            "httpStatus": cap.status,
            "redirects": cap.redirects,
            "bodyComplete": cap.complete,
            "time": datetime.now(timezone.utc).isoformat(),
            "agents": agents,
            "checks": checks,
            "scope": "One final HTTP response and up to 256 KiB of static markup; findings describe this response only.",
        },
        cap,
        settings,
        route_secret,
    )


def demo_capture():
    return Capture(
        "https://atlas.example",
        200,
        [
            ("content-type", "text/html; charset=utf-8"),
            ("strict-transport-security", "max-age=31536000"),
            ("x-content-type-options", "nosniff"),
            ("referrer-policy", "strict-origin-when-cross-origin"),
            ("set-cookie", "theme=demo-secret; Path=/; SameSite=Lax"),
        ],
        '<html><head><script src="https://cdn.example/atlas.js"></script></head><body>Atlas sample</body></html>',
        True,
        1,
    )
