import threading
import time
from unittest.mock import patch

from account_case import AccountCase
from aihpra.accounts import db
from aihpra.web import app
from aihpra.workspace import recover


class JobLifecycle(AccountCase):
    def test_cancel_owner_and_restart(self):
        self.register()
        entered = threading.Event()

        def task(cfg, cancel, event, key):
            entered.set()
            cancel.wait(2)
            return {"state": "canceled", "reports": [], "skipped": []}

        with patch("aihpra.workspace.execute", side_effect=task):
            post = self.client.post(
                "/api/jobs", json={"authorized": True, "url": "https://atlas.example"}
            )
            self.assertEqual(post.status_code, 202)
            path = "/api/jobs/" + post.json["id"]
            self.assertTrue(entered.wait(1))
            self.client.post(path, json={})
            for _ in range(50):
                row = self.client.get(path).json
                if row["state"] == "canceled":
                    break
                time.sleep(0.02)
            self.assertEqual(row["state"], "canceled")
        self.register("another@gmail.com")
        self.assertEqual(self.client.get(path).status_code, 404)
        with app.app_context():
            conn = db()
            conn.execute(
                "INSERT INTO assurance_jobs VALUES('old',1,'different-boot','running',?)",
                (int(time.time()),),
            )
            recover(conn)
            self.assertEqual(
                conn.execute(
                    "SELECT state FROM assurance_jobs WHERE id='old'"
                ).fetchone()[0],
                "interrupted",
            )

    def test_unauthorized_and_malformed_inputs(self):
        self.assertEqual(self.client.post("/api/jobs", json={}).status_code, 401)
        self.register()
        cases = [
            {"url": "http://localhost", "authorized": True},
            {"url": "https://example.org", "authorized": False},
            {"url": "https://example.org/logout", "authorized": True},
            {
                "url": "https://example.org",
                "authorized": True,
                "limits": {"seconds": 90},
            },
        ]
        for case in cases:
            self.assertEqual(self.client.post("/api/jobs", json=case).status_code, 400)
        self.assertEqual(
            self.client.post(
                "/api/jobs", json={}, headers={"Origin": "https://foreign.example"}
            ).status_code,
            403,
        )
