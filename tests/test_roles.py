import sqlite3
import unittest
from unittest.mock import patch

from account_case import AccountCase
from aihpra.migrations import change_role, migrate, role_allows


class RoleTests(unittest.TestCase):
    def test_legacy_users_keep_analyst_access_after_migration(self):
        conn = sqlite3.connect(":memory:")
        self.addCleanup(conn.close)
        conn.execute("CREATE TABLE users(id INTEGER PRIMARY KEY, email TEXT, password_hash TEXT)")
        conn.execute("INSERT INTO users VALUES(1, 'synthetic@example.test', 'fixture')")
        conn.commit()
        migrate(conn)
        migrate(conn)
        self.assertEqual(conn.execute("SELECT role FROM users WHERE id=1").fetchone()[0], "analyst")
        with self.assertRaises(sqlite3.IntegrityError):
            conn.execute("UPDATE users SET role='unknown' WHERE id=1")

    def test_reviewer_cannot_submit_workspace_requests(self):
        from aihpra.web import app
        session = {"id": 1, "email": "synthetic@example.test", "workspace": "fixture", "role": "reviewer"}
        with patch("aihpra.accounts.current_session", return_value=session):
            client = app.test_client()
            with client.get("/") as response:
                self.assertEqual(response.status_code, 200)
            with client.post("/api/atoms", json={}) as response:
                self.assertEqual(response.status_code, 403)

    def test_role_change_is_audited_and_unknown_roles_fail_closed(self):
        conn = sqlite3.connect(":memory:")
        self.addCleanup(conn.close)
        conn.execute("CREATE TABLE users(id INTEGER PRIMARY KEY)")
        conn.execute("INSERT INTO users VALUES(1)")
        conn.commit()
        migrate(conn)
        change_role(conn, 1, "reviewer")
        self.assertEqual(conn.execute("SELECT role FROM users").fetchone()[0], "reviewer")
        self.assertEqual(conn.execute("SELECT previous_role,new_role FROM role_changes").fetchone(),
                         ("analyst", "reviewer"))
        self.assertFalse(role_allows("unknown", "GET"))
        self.assertFalse(role_allows("reviewer", "POST"))
        with self.assertRaises(ValueError):
            change_role(conn, 1, "unknown")


class RoleSessionTests(AccountCase):
    def test_existing_session_observes_role_change(self):
        from aihpra.accounts import db
        from aihpra.web import app
        self.register()
        with app.app_context():
            conn = db()
            uid = conn.execute("SELECT id FROM users").fetchone()[0]
            change_role(conn, uid, "reviewer")
        self.assertEqual(self.client.get("/api/auth/session").json["user"]["role"], "reviewer")
        self.assertEqual(self.client.get("/api/sample").status_code, 200)
        self.assertEqual(self.client.post("/api/atoms", json={}).status_code, 403)
