import json
import tempfile
import unittest
from pathlib import Path

from account_case import AccountCase

from scripts import fieldwork as study
from scripts import independent_review as review


class ExaminerTests(AccountCase):
    def test_explain_replays_only_published_case_ids(self):
        url = "/api/benchmarks/response-case/classroom-audio"
        self.assertEqual(self.client.get(url).status_code, 401)
        self.register()
        actual = self.client.get(url).get_json()
        self.assertEqual(actual["actual"]["judgment"], "supported")
        self.assertEqual(actual["actual"]["value"], "missing")
        self.assertIn("<audio", actual["input"]["body"])
        other = self.client.get(
            "/api/benchmarks/response-case/semester-catalog"
        ).get_json()
        self.assertEqual(other["actual"]["faults"], ["truncated"])
        self.assertEqual(
            self.client.get("/api/benchmarks/response-case/unregistered").status_code,
            404,
        )


class FieldworkTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)

    def parent_wave(self):
        rows = []
        for i in range(3):
            rows.append(
                {
                    "id": f"C-{i}",
                    "app": f"app-{i}",
                    "split": "development" if i == 0 else "test",
                    "claimProvenance": "natural",
                    "trace": {
                        "claim": {
                            "route": "r1",
                            "capture": "c1",
                            "scope": "response",
                            "control": "nosniff",
                            "value": "present",
                        }
                    },
                    "artifacts": [
                        {
                            "route": "r1",
                            "capture": "c1",
                            "status": 200,
                            "complete": True,
                            "excerpt": "Private only.",
                        }
                    ],
                }
            )
        review.save(self.root / "roster.json", rows)
        review.save(
            self.root / "commitment.json",
            {"schema": "field/2", "rosterSha256": review.digest(rows)},
        )
        return rows

    def test_parser_reference_is_blind_sealed_and_scored_only_on_holdout(self):
        cases = self.parent_wave()
        fixtures = [
            {
                "caseId": r["id"],
                "scheme": "https",
                "status": 200,
                "complete": True,
                "headers": [["content-type", "text/html"]],
                "body": "<title>Redacted</title>",
            }
            for r in cases
        ]
        src = self.root / "responses.json"
        review.save(src, fixtures)
        wave = self.root / "parser"
        study.prepare_parser(self.root, src, wave)
        self.assertFalse((wave / "parser-results.json").exists())
        packet = review.read(wave / "A/cases.json")
        self.assertEqual(set(packet[0]), {"id", "control", "response"})
        self.assertFalse(any("caseId" in p["response"] for p in packet))
        by_id = {p["id"]: p for p in review.roster(wave)}
        disputed = next(i for i, p in by_id.items() if p["split"] == "test")
        for seat in ("A", "B"):
            returned = self.root / (seat + ".csv")
            review.sheet(
                returned,
                [
                    {
                        "id": p["id"],
                        "evidence_value": "present"
                        if p["id"] == disputed and seat == "B"
                        else "missing",
                        "rationale": "Inspected fields",
                    }
                    for p in packet
                ],
                study.PARSER_FIELDS,
            )
            review.seal(wave, seat, "reviewer-" + seat, returned)
        review.reconcile(wave)
        with self.assertRaises(ValueError):
            study.score_parser(wave, "adjudicator")
        sheet = wave / "adjudication.csv"
        sheet.unlink()
        review.sheet(
            sheet,
            [
                {
                    "id": disputed,
                    "evidence_value": "missing",
                    "rationale": "No header on the supplied response",
                }
            ],
            study.PARSER_FIELDS,
        )
        study.score_parser(wave, "adjudicator")
        result = review.read(wave / "parser-results.json")
        self.assertEqual(
            (result["heldOutCases"], result["correct"], result["heldOutApps"]),
            (2, 2, 2),
        )
        self.assertTrue(all(row["expected"] == "missing" for row in result["cases"]))
        self.assertEqual(
            review.read(wave / "agreement.json")["dimensions"]["test"][
                "evidence_value"
            ]["agreed"],
            1,
        )

    def test_replay_excludes_secrets_and_mismatched_context(self):
        self.parent_wave()
        base = {
            "caseId": "C-2",
            "scheme": "https",
            "complete": True,
            "status": 200,
            "headers": [],
            "body": "",
        }
        for change in (
            {"status": 404},
            {"headers": [["Authorization", "private"]]},
            {"headers": [["Set-Cookie", "sid=private"]]},
            {"caseId": "unknown"},
        ):
            p = self.root / "invalid.json"
            p.write_text(json.dumps([base | change]))
            with self.assertRaises(ValueError):
                study.prepare_parser(self.root, p, self.root / "blocked")
            self.assertFalse((self.root / "blocked").exists())

    def test_task_report_keeps_retests_and_independently_correct_distinct(self):
        path = self.root / "usability.csv"

        def row(task, attempt, completion, decision):
            return {
                "participant": "D01",
                "condition": "keyboard",
                "browser_os": "Safari macOS",
                "task": task,
                "attempt": attempt,
                "completion": completion,
                "decision": decision,
                "seconds": "30",
                "prompts": "1" if completion == "assisted" else "0",
                "confusing_step": "",
                "barrier_id": "",
                "fix_version": "v3" if attempt == "2" else "",
                "retest_outcome": "",
            }

        review.sheet(
            path,
            [
                row("repair", "1", "independent", "incorrect"),
                row("missing", "1", "assisted", "correct"),
                row("repair", "2", "independent", "correct"),
            ],
            study.TASK_FIELDS,
        )
        result = study.usability(path)
        stats = result["firstAttempts"]["keyboard"]
        self.assertEqual(
            (
                stats["attempted"],
                stats["decisions"],
                stats["wrongDecisions"],
                stats["assisted"],
                stats["independentlyCorrect"],
            ),
            (2, 2, 1, 1, 0),
        )
        self.assertEqual(result["retests"]["keyboard"]["independentlyCorrect"], 1)
        self.assertEqual(result["participantCount"], 1)
        self.assertEqual(result["firstAttempts"]["voiceover"]["attempted"], 0)
        self.assertNotIn("D01", json.dumps(result))

    def test_joint_endpoint_requires_both_first_attempts_independently_correct(self):
        path = self.root / "tasks.csv"
        rows = []
        for person, task, completion, decision in [
            ("D01", "repair", "independent", "correct"),
            ("D01", "missing", "independent", "correct"),
            ("D02", "repair", "independent", "correct"),
            ("D02", "missing", "assisted", "correct"),
            ("D03", "repair", "independent", "correct"),
        ]:
            row = dict.fromkeys(study.TASK_FIELDS, "")
            row.update(
                participant=person,
                condition="keyboard",
                browser_os="Safari macOS",
                task=task,
                attempt="1",
                completion=completion,
                decision=decision,
                prompts="1" if completion == "assisted" else "0",
            )
            rows.append(row)
        review.sheet(path, rows, study.TASK_FIELDS)
        endpoint = study.usability(path)["repairAndMissing"]["keyboard"]
        self.assertEqual(
            endpoint,
            {
                "attemptedBoth": 2,
                "independentlyCorrectBoth": 1,
                "observedParticipants": 3,
            },
        )

    def test_field_folder_initializer_protects_existing_work(self):
        folder = self.root / "wave"
        folder.mkdir()
        study.initialize(folder)
        self.assertEqual(review.read(folder / "intake.json"), [])
        (folder / "intake.json").write_text('[{"private":"entered"}]')
        study.initialize(folder)
        self.assertEqual(review.read(folder / "intake.json"), [{"private": "entered"}])
        self.assertTrue((folder / "consents").is_dir())

    def test_duplicate_observations_and_unmatched_retests_fail(self):
        path = self.root / "visits.csv"
        data = dict.fromkeys(study.TASK_FIELDS, "")
        data.update(
            participant="D02",
            condition="voiceover",
            browser_os="Safari macOS",
            task="missing",
            attempt="2",
            completion="independent",
            decision="correct",
            seconds="25",
            prompts="0",
            fix_version="v3",
        )
        review.sheet(path, [data], study.TASK_FIELDS)
        with self.assertRaises(ValueError):
            study.usability(path)
        path.unlink()
        data["attempt"] = "1"
        review.sheet(path, [data, data], study.TASK_FIELDS)
        with self.assertRaises(ValueError):
            study.usability(path)
