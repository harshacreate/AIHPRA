import copy
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from account_case import AccountCase
from aihpra import workspace
from scripts import independent_review as review


def applications():
    return [dict(app=f"app{i}", ownerCode=f"owner{i}", familyCode=f"family{i}",
                 independentlyDeveloped=True, receiptSha256=f"{i:064x}",
                 cases=[{"claimProvenance": "natural"}]) for i in range(5)]


class ExternalReview(unittest.TestCase):
    def test_prospective_split_is_independent_and_locked(self):
        apps = applications()
        selection = review.prospective_split(apps, [])
        self.assertEqual(set(selection.values()), {"test"})
        for key in ("app", "familyCode", "ownerCode", "receiptSha256"):
            duplicate = copy.deepcopy(apps)
            duplicate[1][key] = duplicate[0][key]
            with self.assertRaises(ValueError):
                review.prospective_split(duplicate, [])
        with self.assertRaises(ValueError):
            review.prospective_split(apps[:4], [])
        for key in ("app", "familyCode", "ownerCode"):
            prior = {k: "old" for k in ("app", "ownerCode", "familyCode")}
            prior[key] = apps[0][key].upper()
            with self.assertRaises(ValueError):
                review.prospective_split(apps, [prior])
        apps[4]["independentlyDeveloped"] = False
        with self.assertRaises(ValueError):
            review.prospective_split(apps, [])

    def test_malformed_cases_and_secret_fields_are_rejected(self):
        for value in ("Cookie: session=example", "X-API-Key: example", "token=private"):
            self.assertTrue(review.SENSITIVE.search(value))
        apps = applications()
        apps[0]["cases"] = [None]
        with self.assertRaises(ValueError):
            review.prospective_split(apps, [])

    def test_roles_are_distinct(self):
        with tempfile.TemporaryDirectory() as folder:
            dest = Path(folder)
            review.save(dest / "commitment.json", {"external": True})
            for seat in "AB":
                review.save(dest / f"sealed-{seat}.json", {"reviewer": "reader"+seat})
            with self.assertRaisesRegex(ValueError, "adjudicator"):
                review.check_adjudicator(dest, "readera")
            review.check_adjudicator(dest, "arbiter")

    def test_bootstrap_respects_clusters_and_missing_denominators(self):
        groups = {"A": (0, 2), "B": (3, 3)}
        result = review.cluster_interval(groups)
        self.assertEqual(result, [0.0, 1.0])
        self.assertIsNone(review.cluster_interval({"A": (1, 1)}))
        self.assertIsNone(review.cluster_interval({"A": (0, 0), "B": (0, 0)}))


class JobRecovery(AccountCase):
    def test_scheduler_failure_releases_capacity_and_marks_job(self):
        self.register()
        from threading import BoundedSemaphore
        slots = BoundedSemaphore(1)
        with patch.object(workspace, "SLOTS", slots), patch.object(
            workspace.POOL, "submit", side_effect=RuntimeError("simulated stop")
        ):
            with self.assertLogs("aihpra.workspace", level="ERROR") as records:
                response = self.client.post("/api/jobs", json={
                    "authorized": True, "url": "https://atlas.example"})
            self.assertEqual(response.status_code, 503)
            self.assertTrue(slots.acquire(False))
            self.assertNotIn("atlas.example", str(records.output))
            self.assertNotIn("simulated stop", str(records.output))
            from aihpra.web import app
            with app.app_context():
                row = workspace.db().execute("select state from assurance_jobs").fetchone()
                self.assertEqual(row[0], "failed")

    def test_worker_crash_frees_memory_and_capacity(self):
        from threading import BoundedSemaphore
        self.register()
        slots = BoundedSemaphore(1)
        with patch.object(workspace, "SLOTS", slots), patch.object(
            workspace, "execute", side_effect=RuntimeError("private")
        ), patch.object(workspace.POOL, "submit", side_effect=lambda task: task()):
            with self.assertLogs("aihpra.workspace", level="ERROR") as records:
                result = self.client.post("/api/jobs", json={
                    "authorized": True, "url": "https://atlas.example"})
            uid = result.json["id"]
            self.assertNotIn(uid, workspace.MEM)
            self.assertTrue(slots.acquire(False))
            self.assertEqual(self.client.get("/api/jobs/" + uid).json["state"], "failed")
            self.assertNotIn("private", str(records.output))

    def test_database_error_does_not_consume_capacity(self):
        from threading import BoundedSemaphore
        import sqlite3
        self.register()
        slots = BoundedSemaphore(1)
        with patch.object(workspace, "SLOTS", slots), patch.object(
            workspace, "prune"
        ), patch.object(workspace, "db", side_effect=sqlite3.OperationalError("locked")):
            result = self.client.post("/api/jobs", json={
                "authorized": True, "url": "https://atlas.example"})
            self.assertEqual(result.status_code, 503)
            self.assertTrue(slots.acquire(False))


class LookupConsistency(unittest.TestCase):
    def test_cached_ranking_returns_an_independent_list(self):
        from aihpra import halluscope as h
        h.rank_guidance.cache_clear()
        result = h.retrieve("content security policy")
        self.assertEqual(result[0]["id"], "csp")
        result.clear()
        self.assertEqual(h.retrieve("POLICY content security")[0]["id"], "csp")
        self.assertEqual(h.rank_guidance.cache_info().hits, 1)
        self.assertEqual(h.retrieve(""), [])
        self.assertEqual(h.retrieve("access", limit=0), [])


class EvidenceStudy(unittest.TestCase):
    def test_replay_keeps_archive_separate_from_exploratory_ablations(self):
        from scripts.review_study import study
        result = study()
        self.assertNotIn("structured", result["replayDifferences"])
        self.assertEqual(result["scores"]["minus-context"]["n"], 324)
        self.assertEqual(result["scores"]["structured"]["retained"], 72)
        self.assertEqual(result["scores"]["combined"]["retained"], 36)

    def test_unavailable_is_a_miss_and_never_a_release(self):
        from scripts.review_study import measure
        result = measure([("supported", "unavailable"), ("contradicted", "supported")])
        self.assertEqual(result["bad"], 1)
        self.assertEqual(result["retained"], 0)
        self.assertEqual(result["coverage"], 0.5)
        self.assertEqual(result["macroF1"], 0.0)

    def test_calibration_does_not_read_test_outcomes(self):
        from scripts.review_study import calibrate
        rows = [dict(split="development", expected="neutral", label="entailment",
                     score="1", truncated="False"),
                dict(split="test", expected="entailment", label="entailment",
                     score="1", truncated="False")]
        self.assertIsNone(calibrate(rows)["selected"])
        rows[0]["expected"] = "entailment"
        self.assertEqual(calibrate(rows)["selected"], 0.7)
        rows[1]["expected"] = "contradiction"
        self.assertEqual(calibrate(rows)["selected"], 0.7)
        self.assertEqual(calibrate(rows)["test"]["errors"], 1)

    def test_guided_demo_is_read_only_and_stays_on_fixtures(self):
        from aihpra.web import app
        with app.test_client() as client, patch.object(workspace, "db", side_effect=AssertionError):
            with client.get("/demo") as page:
                self.assertEqual(page.status_code, 200)
            response = client.get("/api/atlas-demo")
            self.assertEqual(response.status_code, 200)
            self.assertEqual([item["change"] for item in response.json], [None, "improved", "incomparable"])
            self.assertNotIn("routeKey", response.text)
            self.assertEqual(client.post("/api/atlas-demo", json={}).status_code, 401)
            self.assertEqual(client.get("/api/jobs/1").status_code, 401)


class NumericalReplay(unittest.TestCase):
    def test_runtime_probe_keeps_one_input_and_all_settings(self):
        from scripts.review_study import probe
        result = probe()
        self.assertEqual(len(result["inputDigest"]), 64)
        self.assertEqual({r["threads"] for r in result["settings"]}, {1, 2})
        self.assertEqual(len(result["settings"]), 4)
        self.assertTrue(all(0 <= r["min"] <= r["max"] <= 1 for r in result["settings"]))
