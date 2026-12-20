"""Transactional, forward-only SQLite schema migrations."""

from datetime import datetime, timezone

ROLES = ("analyst", "reviewer")


def migrate(conn):
    with conn:
        conn.execute("BEGIN IMMEDIATE")
        conn.execute("CREATE TABLE IF NOT EXISTS schema_migrations(version INTEGER PRIMARY KEY)")
        if conn.execute("SELECT 1 FROM schema_migrations WHERE version=1").fetchone():
            return
        columns = {row[1] for row in conn.execute("PRAGMA table_info(users)")}
        if "role" not in columns:
            conn.execute("""ALTER TABLE users ADD COLUMN role TEXT NOT NULL DEFAULT 'analyst'
                            CHECK(role IN ('analyst','reviewer'))""")
        conn.execute("""CREATE TABLE IF NOT EXISTS role_changes(
            id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id),
            previous_role TEXT NOT NULL, new_role TEXT NOT NULL, changed_at TEXT NOT NULL
        )""")
        conn.execute("INSERT INTO schema_migrations(version) VALUES(1)")


def role_allows(role, method):
    return role == "analyst" or (role == "reviewer" and method in ("GET", "HEAD", "OPTIONS"))


def change_role(conn, user_id, role):
    if role not in ROLES or user_id < 1:
        raise ValueError("A valid user ID and role are required.")
    with conn:
        conn.execute("BEGIN IMMEDIATE")
        row = conn.execute("SELECT role FROM users WHERE id=?", (user_id,)).fetchone()
        if not row:
            raise ValueError("User does not exist.")
        if row[0] == role:
            return False
        conn.execute("UPDATE users SET role=? WHERE id=?", (role, user_id))
        conn.execute("INSERT INTO role_changes(user_id,previous_role,new_role,changed_at) VALUES(?,?,?,?)",
                     (user_id, row[0], role, datetime.now(timezone.utc).isoformat()))
    return True
