"""Email ownership, password credentials and revocable server-side sessions."""

import hashlib
import html
import os
import re
import secrets
import smtplib
import sqlite3
import ssl
import time
from email.message import EmailMessage
from pathlib import Path
from urllib.parse import urlsplit

from flask import (
    Blueprint,
    current_app,
    g,
    jsonify,
    redirect,
    request,
    send_from_directory,
)
from werkzeug.security import check_password_hash, generate_password_hash
from .halluscope import ROOT

auth = Blueprint("accounts", __name__)
COOKIE = "aihpra_session"
SESSION_SECONDS = 7 * 86400
DUMMY_HASH = generate_password_hash(secrets.token_urlsafe(32))
SCHEMA = """
CREATE TABLE IF NOT EXISTS users(
 id INTEGER PRIMARY KEY, email TEXT NOT NULL UNIQUE, password_hash TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS challenges(
 digest TEXT PRIMARY KEY, email TEXT NOT NULL, purpose TEXT NOT NULL, expires INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS challenge_email ON challenges(email,purpose);
CREATE TABLE IF NOT EXISTS sessions(
 digest TEXT PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id),
 workspace TEXT NOT NULL, expires INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS session_user ON sessions(user_id);
CREATE TABLE IF NOT EXISTS budgets(
 bucket TEXT PRIMARY KEY, hits INTEGER NOT NULL, expires INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS deployments(
 user_id INTEGER NOT NULL REFERENCES users(id), page_key TEXT NOT NULL, report_id TEXT NOT NULL,
 captured TEXT NOT NULL, states TEXT NOT NULL, PRIMARY KEY(user_id,page_key)
);
"""
MAIL_PATTERN = re.compile(
    r"[A-Za-z0-9.!#$%&'*+/=?^_\x60{|}~-]{1,64}@[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?(?:\.[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?)+",
    re.ASCII,
)


def digest(text):
    return hashlib.sha256(text.encode()).hexdigest()


def db():
    if "accounts_db" not in g:
        conn = sqlite3.connect(current_app.config["AUTH_DB"], timeout=8)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys=ON")
        g.accounts_db = conn
    return g.accounts_db


def init_schema():
    Path(current_app.config["AUTH_DB"]).parent.mkdir(
        mode=0o700, parents=True, exist_ok=True
    )
    conn = db()
    conn.execute("PRAGMA journal_mode=WAL")
    conn.executescript(SCHEMA)
    from .workspace import initialize
    from .migrations import migrate
    initialize(conn)
    migrate(conn)


def install(app):
    mode = os.getenv("AIHPRA_MAIL_MODE", "preview")
    origin = os.getenv("AIHPRA_PUBLIC_ORIGIN", "http://127.0.0.1:8713").rstrip("/")
    p = urlsplit(origin)
    local = p.hostname in ("127.0.0.1", "localhost", "::1")
    if (
        mode not in ("preview", "smtp")
        or p.scheme not in ("http", "https")
        or not p.hostname
        or p.username is not None
        or p.password is not None
        or p.path
        or p.query
        or p.fragment
        or (not local and (mode == "preview" or p.scheme != "https"))
    ):
        raise RuntimeError(
            "Configure a loopback development origin, or an HTTPS public origin with SMTP delivery."
        )
    directory = Path(os.getenv("AIHPRA_DATA_DIR", str(ROOT / "instance")))
    app.config.update(
        AUTH_DB=str(directory / f"accounts-{mode}.sqlite3"),
        PUBLIC_ORIGIN=origin,
        MAIL_MODE=mode,
        MAIL_PREVIEW_URL=os.getenv("MAIL_PREVIEW_URL", "http://127.0.0.1:8714"),
    )

    @app.teardown_appcontext
    def close_accounts(error):
        conn = g.pop("accounts_db", None)
        if conn is not None:
            conn.close()

    app.register_blueprint(auth)
    with app.app_context():
        init_schema()


def deliver(recipient, subject, body):
    preview = current_app.config["MAIL_MODE"] == "preview"
    host = "mailpit" if preview else os.getenv("SMTP_HOST", "")
    sender = "studio@aihpra.test" if preview else os.getenv("SMTP_FROM", "")
    if not host or not sender:
        raise smtplib.SMTPException("Mail sender is not configured.")
    message = EmailMessage()
    message["Subject"], message["From"], message["To"] = subject, sender, recipient
    message.set_content(body)
    link = re.search(r"https?://[^\s]+", body)
    if link:
        target = html.escape(link[0], quote=True)
        label = "Open AIHPRA" if "existing" in subject else subject
        title = html.escape(subject)
        message.add_alternative(
            '<html lang="en"><body style="font:16px/1.6 -apple-system,Arial,sans-serif;color:#302a3a">'
            f'<p>AIHPRA Research Studio</p><h1 style="font-size:24px">{title}</h1>'
            f"<p>{html.escape(body[: link.start()].strip())}</p>"
            f'<p><a style="color:#594181;font-weight:bold" href="{target}">{html.escape(label)}</a></p>'
            f"<p>{html.escape(body[link.end() :].strip())}</p></body></html>",
            subtype="html",
        )

    security = "local" if preview else os.getenv("SMTP_SECURITY", "starttls")
    port = 1025 if preview else int(os.getenv("SMTP_PORT", "587"))
    if security == "ssl":
        client = smtplib.SMTP_SSL(
            host, port, timeout=6, context=ssl.create_default_context()
        )
    elif security in ("starttls", "local") and (preview or security == "starttls"):
        client = smtplib.SMTP(host, port, timeout=6)
    else:
        raise smtplib.SMTPException("Use TLS for outbound mail.")
    with client:
        if security == "starttls":
            client.starttls(context=ssl.create_default_context())
        if not preview and os.getenv("SMTP_USER"):
            client.login(os.environ["SMTP_USER"], os.getenv("SMTP_PASSWORD", ""))
        client.send_message(message)


def email_value(value):
    if isinstance(value, str):
        value = value.strip().lower()
        if len(value) <= 254 and MAIL_PATTERN.fullmatch(value):
            local = value.split("@", 1)[0]
            if (
                not local.startswith(".")
                and not local.endswith(".")
                and ".." not in local
            ):
                return value
    return None


def limited(action, email, per_address, per_client):
    now = int(time.time())
    keys = [
        (digest(f"{action}:mail:{email}"), per_address),
        (digest(f"{action}:ip:{request.remote_addr}"), per_client),
    ]
    with db() as conn:
        conn.execute("BEGIN IMMEDIATE")
        for table in ("budgets", "sessions", "challenges"):
            conn.execute(f"DELETE FROM {table} WHERE expires<=?", (now,))
        for key, maximum in keys:
            record = conn.execute(
                "SELECT hits FROM budgets WHERE bucket=?", (key,)
            ).fetchone()
            if record and record["hits"] >= maximum:
                return True
        conn.executemany(
            "INSERT INTO budgets VALUES(?,1,?) ON CONFLICT(bucket) DO UPDATE SET hits=hits+1",
            [(key, now + 900) for key, _ in keys],
        )
    return False


def current_session():
    cookie = request.cookies.get(COOKIE, "")
    if len(cookie) != 43:
        return None
    return (
        db()
        .execute(
            """SELECT u.id,u.email,u.role,s.workspace FROM sessions s JOIN users u ON u.id=s.user_id
                        WHERE s.digest=? AND s.expires>?""",
            (digest(cookie), int(time.time())),
        )
        .fetchone()
    )


def protect():
    origin = request.headers.get("Origin")
    if request.method == "POST" and origin:
        allowed = {current_app.config["PUBLIC_ORIGIN"]}
        canonical = urlsplit(current_app.config["PUBLIC_ORIGIN"])
        if canonical.hostname in ("127.0.0.1", "localhost"):
            allowed.update(
                f"{canonical.scheme}://{host}:{canonical.port or 80}"
                for host in ("localhost", "127.0.0.1")
            )
        if origin not in allowed:
            return jsonify(error="This request must come from the studio."), 403
    if (
        request.endpoint in (
            "health", "consume", "assets", "atlas_demo",
            "research_dashboard", "research_results",
        )
        or request.blueprint == "accounts"
    ):
        return None
    if request.endpoint == "index" or request.path.startswith("/api/"):
        g.account = current_session()
        if not g.account:
            if request.endpoint == "index":
                return redirect("/account")
            return jsonify(error="Sign in to access this workspace."), 401
        binding = request.headers.get("X-AIHPRA-Workspace")
        if binding and not secrets.compare_digest(
            binding.encode(), g.account["workspace"].encode()
        ):
            return jsonify(error="Your account session changed. Sign in again."), 401
        from .migrations import role_allows
        if not role_allows(g.account["role"], request.method):
            return jsonify(error="Your role cannot submit workspace requests."), 403


def error(message, code):
    return jsonify(error=message), code


def reject_login():
    return error("The email address or password is incorrect.", 401)


def issue_session(conn, uid):
    token = secrets.token_urlsafe(32)
    conn.execute(
        "DELETE FROM sessions WHERE digest=?",
        (digest(request.cookies.get(COOKIE, "")),),
    )
    conn.execute(
        "INSERT INTO sessions VALUES(?,?,?,?)",
        (
            digest(token),
            uid,
            secrets.token_urlsafe(16),
            int(time.time()) + SESSION_SECONDS,
        ),
    )
    return token


def signed_in(token):
    response = jsonify(ok=True)
    response.set_cookie(
        COOKIE,
        token,
        max_age=SESSION_SECONDS,
        httponly=True,
        samesite="Lax",
        path="/",
        secure=current_app.config["PUBLIC_ORIGIN"].startswith("https://"),
    )
    return response


@auth.get("/account")
def page():
    return send_from_directory(ROOT / "site", "account.html")


def minimum_password_length():
    return 8 if current_app.config["MAIL_MODE"] == "preview" else 15


@auth.get("/api/auth/session")
def status():
    user = current_session()
    preview = current_app.config["MAIL_MODE"] == "preview"
    return jsonify(
        user={"email": user["email"], "workspace": user["workspace"], "role": user["role"]} if user else None,
        minimumPasswordLength=minimum_password_length(),
        previewInbox=current_app.config["MAIL_PREVIEW_URL"] if preview else None,
    )


@auth.post("/api/auth/start")
def start():
    data = request.json
    email = email_value(data.get("email"))
    purpose = data.get("purpose")
    if not email or purpose not in ("create", "reset"):
        return error("Enter a valid email address.", 400)
    if limited("mail", email, 5, 32):
        return error("Too many email requests. Try again in 15 minutes.", 429)
    existing = db().execute("SELECT id FROM users WHERE email=?", (email,)).fetchone()
    origin = current_app.config["PUBLIC_ORIGIN"]
    token = None
    if existing and purpose == "create":
        subject = "Sign in to your existing AIHPRA account"
        body = f"An account already exists for this address. Sign in at {origin}/account or choose Forgot password. You can ignore this email if you did not request it."
    elif purpose == "reset" and not existing:
        return jsonify(accepted=True), 202
    else:
        token = secrets.token_urlsafe(32)
        with db() as conn:
            conn.execute(
                "INSERT INTO challenges VALUES(?,?,?,?)",
                (digest(token), email, purpose, int(time.time()) + 1800),
            )
        action = (
            "Create your AIHPRA account"
            if purpose == "create"
            else "Reset your AIHPRA password"
        )
        subject = action
        body = f"{action}\n\nOpen this one-time link in your browser, then choose a password.\n\n{origin}/account#{purpose}/{token}\n\nThis link expires in 30 minutes. If you did not request it, you can ignore this message."
    try:
        deliver(email, subject, body)
    except (OSError, smtplib.SMTPException, ValueError):
        if token:
            with db() as conn:
                conn.execute("DELETE FROM challenges WHERE digest=?", (digest(token),))
        return error(
            "The mail service could not accept the message. Retry or contact the studio operator.",
            503,
        )
    return jsonify(accepted=True), 202


@auth.post("/api/auth/finish")
def finish():
    password = request.json.get("password")
    token = request.json.get("token")
    purpose = request.json.get("purpose")
    minimum = minimum_password_length()
    if not isinstance(password, str) or not minimum <= len(password) <= 128:
        return error(f"Choose a password with {minimum} to 128 characters.", 400)
    if (
        not isinstance(token, str)
        or not re.fullmatch(r"[A-Za-z0-9_-]{43}", token)
        or purpose not in ("create", "reset")
    ):
        return error("Invalid link. Request a new email.", 400)
    key = digest(token)
    query = "SELECT email FROM challenges WHERE digest=? AND purpose=? AND expires>?"
    if not db().execute(query, (key, purpose, int(time.time()))).fetchone():
        return error("This link expired or was already used. Request a new email.", 400)
    encoded = generate_password_hash(password)
    with db() as conn:
        conn.execute("BEGIN IMMEDIATE")
        row = conn.execute(query, (key, purpose, int(time.time()))).fetchone()
        if not row:
            return error(
                "This link expired or was already used. Request a new email.", 400
            )
        email = row["email"]
        if purpose == "create":
            cursor = conn.execute(
                "INSERT INTO users(email,password_hash) VALUES(?,?) ON CONFLICT(email) DO NOTHING",
                (email, encoded),
            )
            if not cursor.rowcount:
                return error(
                    "An account already exists. Sign in or reset your password.", 409
                )
            uid = cursor.lastrowid
        else:
            uid = conn.execute(
                "SELECT id FROM users WHERE email=?", (email,)
            ).fetchone()["id"]
            conn.execute("UPDATE users SET password_hash=? WHERE id=?", (encoded, uid))
            conn.execute("DELETE FROM sessions WHERE user_id=?", (uid,))
        conn.execute("DELETE FROM challenges WHERE email=?", (email,))
        session = issue_session(conn, uid)
    return signed_in(session)


@auth.post("/api/auth/login")
def login():
    email = email_value(request.json.get("email"))
    password = request.json.get("password")
    if not email or not isinstance(password, str) or not 1 <= len(password) <= 128:
        return reject_login()
    if limited("login", email, 10, 80):
        return error("Too many sign-in attempts. Try again in 15 minutes.", 429)
    row = (
        db()
        .execute("SELECT id,password_hash FROM users WHERE email=?", (email,))
        .fetchone()
    )
    matches = check_password_hash(row["password_hash"] if row else DUMMY_HASH, password)
    if not matches or not row:
        return reject_login()
    with db() as conn:
        conn.execute("BEGIN IMMEDIATE")
        if not conn.execute(
            "SELECT 1 FROM users WHERE id=? AND password_hash=?",
            (row["id"], row["password_hash"]),
        ).fetchone():
            return reject_login()
        session = issue_session(conn, row["id"])
        conn.execute(
            "DELETE FROM budgets WHERE bucket=?", (digest(f"login:mail:{email}"),)
        )
    return signed_in(session)


@auth.post("/api/auth/logout")
def logout():
    with db() as conn:
        conn.execute(
            "DELETE FROM sessions WHERE digest=?",
            (digest(request.cookies.get(COOKIE, "")),),
        )
    response = jsonify(ok=True)
    response.delete_cookie(
        COOKIE,
        path="/",
        samesite="Lax",
        httponly=True,
        secure=current_app.config["PUBLIC_ORIGIN"].startswith("https://"),
    )
    return response
