"""One-process execution and owner-scoped, explicitly saved observation baselines."""

import json
import logging
import sqlite3
import secrets
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace

from flask import Blueprint, current_app, g, jsonify, request
from .accounts import db
from .assess import assess, demo_capture
from .assurance import snapshot, compare
from .campaign import execute, plan
from .collect import InputError
from .laboratory import CASES, case

api = Blueprint("assurance", __name__)
POOL = ThreadPoolExecutor(max_workers=2, thread_name_prefix="assurance")
SLOTS = threading.BoundedSemaphore(5)
LOCK = threading.RLock()
MEM = {}
BOOT = secrets.token_hex(12)
DDL = """
CREATE TABLE IF NOT EXISTS assurance_keys(name TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS assurance_history(owner INTEGER NOT NULL, project TEXT NOT NULL, capture TEXT NOT NULL, data TEXT NOT NULL, saved INTEGER NOT NULL, UNIQUE(owner,project,capture));
CREATE TABLE IF NOT EXISTS assurance_jobs(id TEXT PRIMARY KEY, owner INTEGER NOT NULL, boot TEXT NOT NULL, state TEXT NOT NULL, created INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS assurance_baselines(owner INTEGER NOT NULL, project TEXT NOT NULL, data TEXT NOT NULL, saved INTEGER NOT NULL, PRIMARY KEY(owner,project));
"""


def initialize(conn):
    conn.executescript(DDL)
    conn.execute(
        "INSERT OR IGNORE INTO assurance_keys VALUES('route',?)",
        (secrets.token_hex(32),),
    )
    conn.commit()


def recover(conn):
    conn.execute(
        "UPDATE assurance_jobs SET state='interrupted' WHERE boot!=? AND state IN ('queued','running')",
        (BOOT,),
    )
    conn.commit()


def secret():
    return bytes.fromhex(
        db()
        .execute("SELECT value FROM assurance_keys WHERE name='route'")
        .fetchone()[0]
    )


def prune():
    now = time.time()
    with LOCK:
        for key, item in list(MEM.items()):
            if now - item["created"] > 600:
                MEM.pop(key)
    with db() as conn:
        conn.execute(
            "DELETE FROM assurance_baselines WHERE saved<?", (int(now) - 30 * 86400,)
        )
        conn.execute("DELETE FROM assurance_jobs WHERE created<?", (int(now) - 86400,))
        conn.execute(
            "DELETE FROM assurance_history WHERE saved<?", (int(now) - 30 * 86400,)
        )


def remember(owner, report):
    prune()
    with LOCK:
        rows = sorted(
            (v["created"], k) for k, v in MEM.items() if v.get("type") == "capture"
        )
        mine = [(t, k) for t, k in rows if MEM[k]["owner"] == owner]
        if len(mine) >= 16:
            MEM.pop(mine[0][1], None)
        if len(rows) >= 128:
            MEM.pop(rows[0][1], None)
        MEM[report["id"]] = {
            "type": "capture",
            "owner": owner,
            "created": time.time(),
            "snapshot": snapshot(report),
        }
    return report


def demo(stage, key):
    cap = replace(demo_capture(), final_url="https://atlas.example/account")
    changes = {
        "before": {},
        "after": {
            "headers": cap.headers + [("content-security-policy", "default-src 'self'")]
        },
        "lost": {
            "status": 404,
            "headers": [("content-type", "text/plain")],
            "body": "Page unavailable",
        },
    }
    if stage in ("migration-http", "migration-https", "migration-followup"):
        scheme = "http" if stage == "migration-http" else "https"
        origin = scheme + "://migration.example"
        change = changes["after"] if stage == "migration-followup" else {}
        return assess(replace(cap, origin=origin, final_url=origin+"/account", **change), "sample", route_secret=key)
    if stage not in changes:
        raise ValueError("Unknown local fixture stage.")
    return assess(replace(cap, **changes[stage]), "sample", route_secret=key)


@api.get("/api/fixture/<stage>")
def fixture(stage):
    try:
        return jsonify(remember(g.account["id"], demo(stage, secret())))
    except ValueError as exc:
        return jsonify(error=str(exc)), 400


@api.get("/api/fixture/migration-study")
def migration_study():
    key = secret()
    return jsonify(compare(snapshot(demo("migration-http", key)), snapshot(demo("migration-https", key))))


@api.get("/api/projects")
def projects():
    prune()
    rows = db().execute(
        "SELECT project,data,saved FROM assurance_baselines WHERE owner=? ORDER BY saved DESC",
        (g.account["id"],),
    )
    return jsonify(
        projects=[
            {
                "project": r[0],
                "baseline": json.loads(r[1]),
                "saved": r[2],
                "history": [
                    {"id": item[0], "time": item[1]}
                    for item in db().execute(
                        "SELECT capture,json_extract(data,'$.time') FROM assurance_history WHERE owner=? AND project=? ORDER BY rowid DESC",
                        (g.account["id"], r[0]),
                    )
                ],
            }
            for r in rows
        ]
    )


@api.post("/api/inspect")
def inspect_input():
    from .contracts import inspect_json

    try:
        if request.json.get("kind") == "netlify":
            from .config_review import review

            return jsonify(review(request.json.get("text"), request.json.get("route")))
        return jsonify(inspect_json(request.json.get("text"), request.json.get("kind")))
    except ValueError as exc:
        return jsonify(error=str(exc)), 400


@api.post("/api/comparison/<action>")
def comparison(action):
    identifier = request.json.get("report")
    project = request.json.get("project")
    if (
        not isinstance(identifier, str)
        or not isinstance(project, str)
        or len(project) > 128
    ):
        return jsonify(error="Invalid capture or project."), 400
    prune()
    owner = g.account["id"]
    with LOCK:
        cached = MEM.get(identifier)
        if not cached or cached["owner"] != owner or "snapshot" not in cached:
            return jsonify(
                error="The capture expired or is unavailable in this account."
            ), 404
        snap = cached["snapshot"]
    if project != snap["context"]["origin"]:
        return jsonify(error="Choose this capture’s project origin."), 400
    with db() as conn:
        conn.execute("BEGIN IMMEDIATE")
        row = conn.execute(
            "SELECT data FROM assurance_baselines WHERE owner=? AND project=?",
            (owner, project),
        ).fetchone()
        prior = json.loads(row[0]) if row else None
        if action == "compare":
            revision = request.json.get("revision")
            if revision is not None:
                if not isinstance(revision, str):
                    return jsonify(error="Invalid revision."), 400
                stored = conn.execute(
                    "SELECT data FROM assurance_history WHERE owner=? AND project=? AND capture=?",
                    (owner, project, revision),
                ).fetchone()
                if not stored:
                    return jsonify(error="Revision unavailable."), 404
                prior = json.loads(stored[0])
            return jsonify(comparison=compare(prior, snap) if prior else None)
        if action != "promote":
            return jsonify(error="Unknown baseline action."), 404
        if request.json.get("previous") != (prior["id"] if prior else None):
            return jsonify(error="Baseline changed. Refresh before promotion."), 409
        if (
            not 200 <= snap["context"]["status"] < 300
            or not snap["context"]["complete"]
        ):
            return jsonify(error="Promote a successful complete capture."), 400
        count = conn.execute(
            "SELECT count(*) FROM assurance_baselines WHERE owner=?", (owner,)
        ).fetchone()[0]
        if not prior and count >= 16:
            return jsonify(error="Remove a baseline to create another project."), 409
        if prior and prior["id"] != snap["id"]:
            conn.execute(
                "INSERT OR REPLACE INTO assurance_history SELECT owner,project,?,data,saved FROM assurance_baselines WHERE owner=? AND project=?",
                (prior["id"], owner, project),
            )
            conn.execute(
                "DELETE FROM assurance_history WHERE owner=? AND project=? AND rowid NOT IN (SELECT rowid FROM assurance_history WHERE owner=? AND project=? ORDER BY rowid DESC LIMIT 3)",
                (owner, project, owner, project),
            )
        conn.execute(
            "INSERT OR REPLACE INTO assurance_baselines VALUES(?,?,?,?)",
            (owner, project, json.dumps(snap), int(time.time())),
        )
    return jsonify(id=snap["id"], expiresDays=30)


@api.post("/api/projects/remove")
def remove_project():
    name = request.json.get("project")
    if not isinstance(name, str):
        return jsonify(error="Invalid project."), 400
    with db() as conn:
        conn.execute(
            "DELETE FROM assurance_baselines WHERE owner=? AND project=?",
            (g.account["id"], name),
        )
        conn.execute(
            "DELETE FROM assurance_history WHERE owner=? AND project=?",
            (g.account["id"], name),
        )
    return jsonify(removed=True)


@api.route("/api/interventions", methods=["GET", "POST"])
def interventions():
    if request.method == "GET":
        return jsonify(cases=[{"id": k, "label": v[0]} for k, v in CASES.items()])
    try:
        return jsonify(
            case(request.json.get("case", "scope"), request.json.get("trace"))
        )
    except (TypeError, ValueError):
        return jsonify(error="Choose a valid mutation and a bounded trace."), 400


TRIAL_SLOT = threading.BoundedSemaphore(1)


@api.route("/api/config-trial", methods=["GET", "POST"])
def config_trial():
    from .config_trial import preview
    from .lab_socket import request_trial

    if request.method == "GET":
        return jsonify(preview())
    payload = request.get_json(silent=True)
    if (
        not isinstance(payload, dict)
        or set(payload) != {"reviewed", "digest"}
        or payload["reviewed"] is not True
    ):
        return jsonify(error="Review the fixed fixture diff first."), 400
    if not TRIAL_SLOT.acquire(blocking=False):
        return jsonify(error="A fixture trial is running."), 429
    try:
        return jsonify(request_trial(payload["digest"]))
    except ValueError as error:
        return jsonify(error=str(error)), 400
    except OSError:
        return jsonify(
            error="Isolated fixture unavailable. Start the config-lab Compose service."
        ), 503
    finally:
        TRIAL_SLOT.release()


@api.post("/api/atoms")
def atoms():
    import re
    from .halluscope import audit, validate_trace

    payload = request.json
    text = payload.get("text")
    obs = payload.get("evidence")
    refs = payload.get("retrieved")
    if (
        not isinstance(text, str)
        or len(text) > 640
        or not isinstance(obs, list)
        or len(obs) > 32
        or not all(isinstance(e, dict) for e in obs)
    ):
        return jsonify(error="Provide a bounded conjunction and observation list."), 400
    parts = re.split(r"\s+AND\s+", text.strip(), flags=re.I)
    if not 1 <= len(parts) <= 8:
        return jsonify(error="Use up to eight atomic clauses."), 400
    result = []
    for part in parts:
        match = re.fullmatch(
            r"([\w-]+) is (present|missing|unknown) on (this response|the site)",
            part,
            re.I,
        )
        if not match:
            return jsonify(
                originalText=text,
                decomposition="uncertain",
                error="Use: control is present or missing on this response or the site. Join clauses with AND.",
            ), 400
        control, value, scope = [v.lower() for v in match.groups()]
        found = [e for e in obs if e.get("control") == control]
        first = found[0] if len(found) == 1 else {}
        claim = {
            "control": control,
            "value": value,
            "scope": "site" if scope == "the site" else "response",
            "citation": first.get("id", "unresolved"),
        }
        for field in ("capture", "route"):
            if field in first:
                claim[field] = first[field]
        trace = {"claim": claim, "evidence": obs, "retrieved": refs}
        if not validate_trace(trace):
            return jsonify(error="Unknown control or malformed evidence."), 400
        result.append({"text": part, "claim": claim, "result": audit(trace)})
    return jsonify(
        schema="atomic-claims/1",
        originalText=text,
        decomposition="exact grammar",
        atoms=result,
    )


def record_failure(uid: str, phase: str) -> None:
    logger = logging.getLogger(__name__)
    logger.error(json.dumps({"event": "job_failed", "phase": phase}))
    try:
        with db() as conn:
            conn.execute("UPDATE assurance_jobs SET state='failed' WHERE id=?", (uid,))
    except sqlite3.Error:
        logger.error('{"event":"job_state_unavailable"}')


@api.post("/api/jobs")
def submit():
    try:
        config = plan(request.json)
    except InputError as exc:
        return jsonify(error=str(exc)), 400
    owner = g.account["id"]
    uid = secrets.token_hex(16)
    app = current_app._get_current_object()
    if not SLOTS.acquire(False):
        return jsonify(error="Job capacity reached."), 429
    try:
        prune()
        with db() as conn:
            conn.execute("BEGIN IMMEDIATE")
            count = conn.execute(
                "SELECT count(*) FROM assurance_jobs WHERE owner=? AND created>?",
                (owner, int(time.time()) - 60),
            ).fetchone()[0]
            if count < 6:
                conn.execute(
                    "INSERT INTO assurance_jobs VALUES(?,?,?,?,?)",
                    (uid, owner, BOOT, "queued", int(time.time())),
                )
    except sqlite3.Error:
        SLOTS.release()
        logging.getLogger(__name__).error('{"event":"job_storage_unavailable"}')
        return jsonify(error="Job storage is busy. Please try again later."), 503
    if count >= 6:
        SLOTS.release()
        return jsonify(error="Assessment start limit reached."), 429
    item = {
        "type": "job",
        "owner": owner,
        "created": time.time(),
        "cancel": threading.Event(),
        "events": [],
        "result": None,
    }
    with LOCK:
        old = sorted(
            (v["created"], k)
            for k, v in MEM.items()
            if v["type"] == "job" and v["result"] is not None
        )
        if len(old) >= 24:
            MEM.pop(old[0][1], None)
        MEM[uid] = item

    def event(state, route):
        with LOCK:
            item["events"].append(
                {"event": state, "routeKey": route, "at": round(time.time(), 3)}
            )

    def run():
        try:
            with app.app_context():
                with db() as conn:
                    conn.execute(
                        "UPDATE assurance_jobs SET state='running' WHERE id=?", (uid,)
                    )
                result = execute(config, item["cancel"], event, key=secret())
                for report in result["reports"]:
                    remember(owner, report)
                with LOCK:
                    item["result"] = result
                with db() as conn:
                    conn.execute(
                        "UPDATE assurance_jobs SET state=? WHERE id=?",
                        (result["state"], uid),
                    )
        except Exception:
            with LOCK:
                MEM.pop(uid, None)
            with app.app_context():
                record_failure(uid, "execution")
        finally:
            SLOTS.release()

    try:
        POOL.submit(run)
    except RuntimeError:
        with LOCK:
            MEM.pop(uid, None)
        SLOTS.release()
        record_failure(uid, "submission")
        return jsonify(error="Worker unavailable. Try again later."), 503
    return jsonify(id=uid, state="queued"), 202


@api.route("/api/jobs/<uid>", methods=["GET", "POST"])
def job(uid):
    prune()
    row = (
        db()
        .execute(
            "SELECT state FROM assurance_jobs WHERE owner=? AND id=?",
            (g.account["id"], uid),
        )
        .fetchone()
    )
    if not row:
        return jsonify(error="Job unavailable."), 404
    with LOCK:
        item = MEM.get(uid)
        if request.method == "POST" and item:
            item["cancel"].set()
        return jsonify(
            id=uid,
            state=row[0],
            events=list(item["events"]) if item else [],
            result=item["result"] if item else None,
            retention="ephemeral" if item else "expired or interrupted",
        )
