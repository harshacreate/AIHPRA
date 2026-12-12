"""Passive collection over an operator-selected navigation manifest. No model has network access."""

import re
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from html.parser import HTMLParser
from urllib.parse import urljoin, unquote, urlsplit

from .assess import assess, document
from .assurance import route_key
from .collect import InputError, FetchError, collect, parse_target
from .deployments import domain_url

BOUNDS = {
    "pages": (1, 6, 3),
    "depth": (0, 3, 1),
    "requests": (1, 12, 6),
    "seconds": (1, 30, 12),
    "concurrency": (1, 2, 1),
    "redirects": (0, 3, 1),
    "bodyBytes": (1024, 262144, 65536),
}
ACTIONS = re.compile(
    r"(?:^|[^a-z])(logout|logoff|signout|sign-out|delete|remove|unsubscribe|confirm|activate|purchase|checkout|transfer|reset|revoke|destroy)(?:[^a-z]|$)",
    re.I,
)


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []
        self.base = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "base" and self.base is None:
            self.base = attrs.get("href")
        if tag == "a" and attrs.get("href") and len(self.links) < 150:
            self.links.append(attrs["href"][:2049])


def permitted_path(url):
    subject = unquote(unquote(urlsplit(url).path + "?" + urlsplit(url).query))
    return not ACTIONS.search(subject)


def plan(data):
    if data.get("authorized") is not True:
        raise InputError("Confirm authorization for the selected pages.")
    start = domain_url(data.get("url"))
    if not permitted_path(start):
        raise InputError("Select a read-only document route.")
    p = urlsplit(start)
    origin = f"{p.scheme}://{p.netloc}"
    raw = data.get("routes", [])
    supplied = data.get("limits", {})
    if (
        not isinstance(raw, list)
        or len(raw) > 24
        or not isinstance(supplied, dict)
        or set(supplied) - BOUNDS.keys()
    ):
        raise InputError("Provide at most 24 routes and recognized collection limits.")
    routes = {start}
    for value in raw:
        if not isinstance(value, str) or len(value) > 2048:
            raise InputError("Invalid route.")
        target = domain_url(urljoin(start, value))
        u = urlsplit(target)
        if (u.scheme, u.netloc) != (p.scheme, p.netloc):
            raise InputError("All routes must have the same origin.")
        routes.add(target)
    limits = {}
    for name, (lo, hi, default) in BOUNDS.items():
        v = supplied.get(name, default)
        if type(v) is not int or not lo <= v <= hi:
            raise InputError(f"{name} must be between {lo} and {hi}.")
        limits[name] = v
    return {"start": start, "origin": origin, "routes": routes, "limits": limits}


def execute(config, cancel, event, fetch=collect, key=None):
    limits = config["limits"]
    origin = config["origin"]
    approved = config["routes"]
    deadline = time.monotonic() + limits["seconds"]
    lock = threading.Lock()
    requested = 0
    visited = set()
    reports = []
    skipped = []
    excluded = {"unlistedLinks": 0, "invalidLinks": 0, "duplicates": 0}
    failures = 0
    manifest = []
    pending = [config["start"]]
    depth = 0
    requested_urls = set()

    def skip(url, reason):
        if len(skipped) < 64:
            skipped.append({"routeKey": route_key(url, key), "reason": reason})

    def permit(url):
        nonlocal requested
        with lock:
            if cancel.is_set():
                raise FetchError("Canceled.")
            if time.monotonic() >= deadline:
                raise FetchError("Job deadline reached.")
            if url not in approved or not permitted_path(url):
                raise FetchError("Route outside approved read-only manifest.")
            if url in requested_urls:
                raise FetchError("Duplicate request withheld.")
            if requested >= limits["requests"]:
                raise FetchError("Request budget reached.")
            requested_urls.add(url)
            requested += 1

    def read(url):
        try:
            cap = fetch(
                url,
                allowed_origin=origin,
                deadline=deadline,
                max_redirects=limits["redirects"],
                body_limit=limits["bodyBytes"],
                permit=permit,
            )
            report = assess(
                cap,
                settings={
                    **limits,
                    "mode": "manifest",
                    "manifest": sorted(route_key(u, key) for u in approved),
                },
                route_secret=key,
            )
            links = Links()
            if document(cap) and 200 <= cap.status < 300:
                links.feed(cap.body)
            base = urljoin(cap.final_url or url, links.base or "")
            return report, [urljoin(base, v) for v in links.links], None
        except (InputError, FetchError) as exc:
            return None, [], str(exc)
        except Exception:
            return None, [], "A worker failed to process this response."

    with ThreadPoolExecutor(max_workers=limits["concurrency"]) as pool:
        while (
            pending
            and depth <= limits["depth"]
            and not cancel.is_set()
            and time.monotonic() < deadline
        ):
            batch = pending[: max(0, limits["pages"] - len(visited))]
            if not batch:
                break
            pending = []
            visited.update(batch)
            for url in batch:
                event("collecting", route_key(url, key))
            for url, (report, links, error) in zip(batch, pool.map(read, batch)):
                if error:
                    manifest.append(
                        {
                            "routeKey": route_key(url, key),
                            "state": "failed",
                            "reason": error,
                        }
                    )
                    skip(url, error)
                    failures += 1
                    event("failed-page", route_key(url, key))
                    continue
                reports.append(report)
                manifest.append(
                    {
                        "routeKey": route_key(url, key),
                        "state": "visited"
                        if 200 <= report["httpStatus"] < 300
                        else "unassessed",
                        "status": report["httpStatus"],
                        "capture": report["captureId"],
                    }
                )
                event("assessed", route_key(url, key))
                for link in links:
                    try:
                        candidate = parse_target(link).geturl()
                    except InputError:
                        excluded["invalidLinks"] += 1
                        continue
                    if candidate in visited or candidate in pending:
                        excluded["duplicates"] += 1
                        continue
                    if candidate not in approved:
                        excluded["unlistedLinks"] += 1
                        if len(manifest) < 96:
                            manifest.append(
                                {
                                    "routeKey": route_key(candidate, key),
                                    "state": "out-of-scope",
                                    "reason": "Outside approved manifest; not requested.",
                                }
                            )
                        continue
                    if not permitted_path(candidate):
                        skip(candidate, "Action-like route withheld.")
                        continue
                    pending.append(candidate)
            depth += 1
    for url in sorted(approved - visited):
        if not any(s["routeKey"] == route_key(url, key) for s in skipped):
            skip(url, "Unreached within route, page, depth or time budget.")
    state = (
        "canceled"
        if cancel.is_set()
        else "failed"
        if not reports
        else "partial"
        if skipped
        or failures
        or any(
            not r["bodyComplete"]
            or not 200 <= r["httpStatus"] < 300
            or any(a["state"] == "failed" for a in r["agents"])
            for r in reports
        )
        else "completed"
    )
    return {
        "state": state,
        "reports": reports,
        "skipped": skipped,
        "routeManifest": manifest
        + [
            dict(item, state="skipped")
            for item in skipped
            if item["routeKey"] not in {m["routeKey"] for m in manifest}
        ],
        "excludedLinkCounts": excluded,
        "requests": requested,
        "limits": limits,
        "approved": len(approved),
        "visited": len(visited),
        "completedPages": len(reports),
    }
