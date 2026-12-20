import base64
from functools import lru_cache
import json
import secrets
import threading
import time
from collections import deque
from flask import Flask, g, jsonify, request, send_from_directory
from werkzeug.exceptions import HTTPException
from . import accounts, deployments
from .collect import collect, FetchError, InputError
from .assess import assess, demo_capture
from .evaluate import evaluate
from .halluscope import ROOT, CORPUS, audit, validate_trace

app = Flask(__name__, static_folder=None)
app.config.update(MAX_CONTENT_LENGTH=384 * 1024)
scan_slots = threading.BoundedSemaphore(3)
lock = threading.Lock()
starts = deque()
handoffs = {}


def fail(message, status):
    return jsonify(error=message), status


@app.after_request
def headers(response):
    response.headers.update(
        {
            "Cache-Control": "no-store",
            "X-Content-Type-Options": "nosniff",
            "X-Frame-Options": "DENY",
            "Referrer-Policy": "no-referrer",
            "Permissions-Policy": "camera=(), microphone=(), geolocation=()",
            "Content-Security-Policy": "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'; font-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'; object-src 'none'",
        }
    )
    return response


@app.errorhandler(HTTPException)
def http_error(error):
    return fail(error.description, error.code)


@app.before_request
def json_only():
    if request.method == "POST":
        if request.mimetype != "application/json":
            return fail("Send a JSON request.", 415)
        if not isinstance(request.get_json(silent=True), dict):
            return fail("Expected a JSON object.", 400)


accounts.install(app)
from . import workspace

app.register_blueprint(workspace.api)
app.before_request(accounts.protect)


@app.get("/")
def index():
    return send_from_directory(ROOT / "site", "index.html")


@app.get("/assets/<path:name>")
def assets(name):
    if name in ("index.html", "account.html"):
        return fail("Use the studio entry point.", 404)
    return send_from_directory(ROOT / "site", name)


@app.get("/demo")
def guide():
    return send_from_directory(ROOT / "site", "demo.html")


@app.get("/research/evidence-budget")
def research_dashboard():
    return send_from_directory(ROOT / "site", "research.html")


@app.get("/api/research/evidence-budget")
def research_results():
    try:
        report = json.loads((ROOT / "benchmarks/evidence-budget-v1/results.json").read_text())
    except (OSError, ValueError):
        return fail("The frozen research results are unavailable.", 503)
    return jsonify(report)


@lru_cache(maxsize=1)
def atlas_steps() -> tuple[dict, ...]:
    """Run the bundled examples once per process. Expose only public facts."""
    from .workspace import demo
    from .assurance import compare, snapshot

    steps = []
    baseline = None
    for stage in ("before", "after", "lost"):
        report = demo(stage, b"local-atlas-fixture")
        current = snapshot(report)
        finding = next(r for r in report["checks"] if r["id"] == "csp")
        state = None
        if baseline is None:
            baseline = current
        else:
            changes = compare(baseline, current)["changes"]
            state = next(c["state"] for c in changes if c["control"] == "csp")
        steps.append(dict(status=report["httpStatus"], observation=finding["observation"],
                          judgment=finding["audit"]["judgment"],
                          decision=finding["audit"]["release"], change=state))
    return tuple(steps)


@app.get("/api/atlas-demo")
def atlas_demo():
    return jsonify(atlas_steps())


@app.get("/api/health")
def health():
    return jsonify(status="ready", version="2.1")


@app.get("/api/study")
@app.get("/api/benchmarks/archive")
def archived_benchmark():
    return send_from_directory(
        ROOT / "benchmarks/archived", "results.json", mimetype="application/json"
    )


@app.get("/api/reference")
def reference():
    from .workers import registry

    result = json.loads((ROOT / "research/language-results.json").read_text())
    return jsonify(
        corpus=CORPUS,
        workers=registry(),
        asvs=json.loads((ROOT / "research/asvs-index.json").read_text()),
        evaluation=evaluate(),
        languageEvaluation={
            k: result[k]
            for k in ("cases", "correct", "macroF1", "belowThreshold", "confusion")
        },
    )


@app.get("/api/sample")
def sample():
    return jsonify(
        workspace.remember(
            g.account["id"], workspace.demo("before", workspace.secret())
        )
    )


@app.get("/api/benchmarks/pilot")
def pilot_result():
    return send_from_directory(
        ROOT / "benchmarks/pilot", "results.json", mimetype="application/json"
    )


@app.post("/api/assess")
def live():
    with lock:
        now = time.monotonic()
        while starts and starts[0] < now - 60:
            starts.popleft()
        if len(starts) >= 24 or not scan_slots.acquire(blocking=False):
            return fail("Assessment capacity reached. Retry in a minute.", 429)
        starts.append(now)
    try:
        target = deployments.domain_url(request.json.get("url"))
        from urllib.parse import urlsplit

        address = urlsplit(target)
        from .campaign import permitted_path

        def readonly(url):
            if not permitted_path(url):
                raise InputError("Choose a read-only document route.")

        capture = collect(
            target,
            allowed_origin=f"{address.scheme}://{address.netloc}",
            permit=readonly,
        )
        report = assess(capture, route_secret=workspace.secret())
        workspace.remember(g.account["id"], report)
        report["deployment"] = deployments.record(
            g.account["id"], target, capture, report
        )
        return jsonify(report)
    except InputError as exc:
        return fail(str(exc), 400)
    except FetchError as exc:
        return fail(str(exc), 422)
    finally:
        scan_slots.release()


@app.post("/api/combined")
def combined():
    from .selection import combined_replay
    from .replay import GATE

    trace = request.get_json(silent=True)
    if not validate_trace(trace):
        return fail("Malformed trace.", 400)
    if not GATE.acquire(blocking=False):
        return fail("Model busy.", 429)
    try:
        return jsonify(combined_replay(trace))
    except Exception:
        return fail("Model unavailable; combined decision withheld.", 503)
    finally:
        GATE.release()


@app.get("/api/benchmarks/capstone")
def capstone():
    return send_from_directory(
        ROOT / "benchmarks/reviewer", "results.json", mimetype="application/json"
    )


@app.get("/api/benchmarks/response-case/<case_id>")
def response_case(case_id):
    from scripts.submission_eval import load_design, replay_response, VERIFIER, RULES, FRESH_SHA

    design = load_design()
    label = next((row for row in design["cases"] if row["id"] == case_id), None)
    if label is None:
        return fail("Unknown published fixture.", 404)
    case = design["defaults"] | label
    check = replay_response(case)
    observation = check["trace"]["evidence"][0]
    return jsonify(
        id=case_id, control=case["control"], ruleVersion=RULES, verifier=VERIFIER,
        choices=[{"id":r["id"], "control":r["control"]} for r in design["cases"]],
        input={k:case[k] for k in ("scheme","status","media","headers","body","complete")},
        actual={"value":observation["value"], "coverage":check["coverage"],
                "judgment":check["audit"]["judgment"],"faults":check["audit"]["failures"],
                "observation":observation["summary"],"reason":check["audit"]["reason"]},
        reference={k:case[k] for k in ("value","judgment","faults")}, designSha256=FRESH_SHA
    )


@app.get("/api/benchmarks/distinction")
def distinction_viva():
    archive = ROOT / "benchmarks/distinction"
    methods = json.loads((archive / "docker/summary.json").read_text())["syntheticFamilyHoldout"]
    return jsonify(
        methods=methods,
        docker=json.loads((archive / "docker/case-240.json").read_text()),
        macos=json.loads((archive / "macos/case-240.json").read_text()),
    )


@app.post("/api/audit")
def verify():
    trace = request.json
    if not validate_trace(trace):
        return fail(
            "Use trace/1 or trace/2 with a bounded claim, observation list and retrieved control IDs.",
            400,
        )
    return jsonify(audit(trace))


def expire(ticket):
    with lock:
        handoffs.pop(ticket, None)


@app.post("/api/editor")
def editor():
    encrypted = request.json.get("sealed")
    if not isinstance(encrypted, str) or not 24 <= len(encrypted) <= 360000:
        return fail("Invalid encrypted document.", 400)
    try:
        base64.b64decode(encrypted, validate=True)
    except ValueError:
        return fail("Invalid encrypted document.", 400)
    with lock:
        if len(handoffs) >= 24:
            return fail("The editor queue is full. Retry in one minute.", 429)
        ticket = secrets.token_urlsafe(32)
        handoffs[ticket] = (time.monotonic() + 60, encrypted)
    timer = threading.Timer(60, expire, args=(ticket,))
    timer.daemon = True
    timer.start()
    return jsonify(ticket=ticket)


@app.post("/api/editor/consume")
def consume():
    token = request.json.get("ticket")
    if not isinstance(token, str) or len(token) > 64:
        return fail("Invalid editor ticket.", 400)
    with lock:
        item = handoffs.pop(token, None)
    if item is None or item[0] < time.monotonic():
        return fail("This editor handoff has expired or was already opened.", 410)
    return jsonify(sealed=item[1])


@app.post("/api/replay")
def semantic_replay():
    from .replay import GATE, validate, replay

    if not validate(request.json):
        return fail(
            "Provide one claim (up to 420 characters), one to four source passages (up to 1800 characters each), and a valid citation index.",
            400,
        )
    if not GATE.acquire(blocking=False):
        return fail("The local model is busy. Retry shortly.", 429)
    try:
        return jsonify(replay(request.json))
    except Exception:
        return fail(
            "The local NLI adapter is unavailable. Structured verification remains available.",
            503,
        )
    finally:
        GATE.release()
