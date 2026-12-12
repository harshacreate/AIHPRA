"""Two real HTTP campaigns against a fixed, disposable static-site adapter."""

import difflib
import hashlib
import json
from http.client import HTTPConnection
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Event, Thread
from urllib.parse import urlsplit
import tomllib
from .assurance import compare, snapshot
from .campaign import execute, plan
from .collect import Capture
from .config_review import AFTER, BEFORE, review

ORIGIN = "http://static.fixture.example"
ROUTES = ("/", "/guide", "/unavailable")
KEY = b"public controlled static fixture"


def preview():
    diff = "".join(
        difflib.unified_diff(
            BEFORE.splitlines(True),
            AFTER.splitlines(True),
            fromfile="a/netlify.toml",
            tofile="b/netlify.toml",
        )
    )
    return {
        "diff": diff,
        "digest": hashlib.sha256(diff.encode()).hexdigest(),
        "sourceBefore": review(BEFORE, "/"),
        "sourceAfter": review(AFTER, "/"),
    }


def run_trial(digest):
    if digest != preview()["digest"]:
        raise ValueError("Review the current fixture diff before running the trial.")

    class Static(BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(200 if self.path in ROUTES[:2] else 404)
            self.send_header("Content-Type", "text/html")
            for k, v in self.server.declared.items():
                self.send_header(k, v)
            self.end_headers()
            self.wfile.write(
                b'<a href="/guide">Guide</a><a href="/unavailable">Unavailable</a><a href="/unlisted">Elsewhere</a>'
            )

        def log_message(self, *args):
            pass

    with ThreadingHTTPServer(("127.0.0.1", 0), Static) as server:
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()

        def fetch(url, *, permit, **limits):
            path = urlsplit(url).path
            if path not in ROUTES or url != ORIGIN + path:
                raise ValueError("Unknown fixture route.")
            permit(url)
            conn = HTTPConnection("127.0.0.1", server.server_port, timeout=2)
            try:
                conn.request("GET", path)
                response = conn.getresponse()
                return Capture(
                    ORIGIN,
                    response.status,
                    response.getheaders(),
                    response.read(4096).decode(),
                    True,
                    0,
                    url,
                )
            finally:
                conn.close()

        cfg = plan({"url": ORIGIN + "/", "routes": list(ROUTES), "authorized": True})
        campaigns = []
        try:
            for source in (BEFORE, AFTER):
                server.declared = tomllib.loads(source)["headers"][0]["values"]
                campaigns.append(execute(cfg, Event(), lambda *_: None, fetch, key=KEY))
        finally:
            server.shutdown()
            thread.join(2)
    from .assurance import route_key

    pairs = [
        {r["context"]["routeKey"]: snapshot(r) for r in campaign["reports"]}
        for campaign in campaigns
    ]
    rows = []
    for path in ROUTES:
        key = route_key(ORIGIN + path, KEY)
        if any(key not in p for p in pairs):
            rows.append(
                {
                    "route": path,
                    "change": "unassessed",
                    "beforeEvidence": None,
                    "afterEvidence": None,
                }
            )
            continue
        comparison = compare(pairs[0][key], pairs[1][key])
        item = next(c for c in comparison["changes"] if c["control"] == "nosniff")
        rows.append(
            {
                "route": path,
                "change": item["state"],
                "status": pairs[1][key]["context"]["status"],
                "reasons": comparison["reasons"],
                "beforeEvidence": item["before"],
                "afterEvidence": item["after"],
            }
        )
    return {
        "adapter": "local static header fixture/1",
        "control": "nosniff",
        "reviewedDigest": digest,
        "routes": rows,
        "requests": [x["requests"] for x in campaigns],
        "campaignStates": [x["state"] for x in campaigns],
        "excludedLinks": [x["excludedLinkCounts"] for x in campaigns],
    }
