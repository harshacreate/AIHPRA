import unittest

from aihpra.assess import assess
from aihpra.collect import Capture
from aihpra.halluscope import audit
from scripts.distinction_study import family_holdout


class TruncationTests(unittest.TestCase):
    def test_reserved_slide_retains_reason_for_withholding(self):
        slide = next(
            c for c in family_holdout() if c["id"] == "photography-index/slide"
        )
        obs = slide["trace"]["evidence"][0]
        self.assertTrue(obs.get("truncated"))
        result = audit(slide["trace"])
        self.assertEqual(result["judgment"], "insufficient-evidence")
        self.assertEqual(result["failures"], ["truncated"])
        self.assertIn("truncated", result["reason"].lower())

    def test_decisive_observations_and_unrelated_unknowns_survive_partial_capture(self):
        origin = "https://fixture.example"
        report = assess(
            Capture(
                origin,
                200,
                [("Content-Type", "text/html"), ("X-Frame-Options", "DENY")],
                "<img src='http://media.example/x'><script src='https://media.example/code.js'></script>",
                False,
                0,
                origin + "/",
            )
        )
        checks = {c["id"]: c for c in report["checks"]}
        for name in ("mixed", "integrity", "framing"):
            self.assertEqual(checks[name]["audit"]["judgment"], "supported")
            self.assertFalse(checks[name]["trace"]["evidence"][0].get("truncated"))
        self.assertEqual(checks["cookies"]["audit"]["failures"], ["inapplicable"])


class RecoveryTests(unittest.TestCase):
    def setUp(self):
        import tempfile
        from pathlib import Path

        from scripts import independent_review as field

        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.dest = Path(self.folder.name)
        rows = [{"id": "c1", "app": "app-a", "split": "test"}]
        field.save(self.dest / "roster.json", rows)
        field.save(self.dest / "commitment.json", {"rosterSha256": field.digest(rows)})
        for seat, judgment, release in [
            ("A", "supported", "release"),
            ("B", "insufficient-evidence", "withhold"),
        ]:
            labels = self.dest / f"{seat}.csv"
            field.sheet(
                labels,
                [
                    {
                        "id": "c1",
                        "evidence_value": "present",
                        "judgment": judgment,
                        "release": release,
                        "faults": "none",
                        "rationale": "test only",
                    }
                ],
            )
            field.seal(self.dest, seat, "reviewer-" + seat, labels)

    def test_interrupted_reconcile_completes_missing_sheet(self):
        from unittest.mock import patch

        from scripts import independent_review as field

        with (
            patch.object(field, "sheet", side_effect=InterruptedError),
            self.assertRaises(InterruptedError),
        ):
            field.reconcile(self.dest)
        agreement = (self.dest / "agreement.json").read_bytes()
        self.assertFalse((self.dest / "adjudication.csv").exists())
        field.reconcile(self.dest)
        self.assertIn("c1", (self.dest / "adjudication.csv").read_text())
        self.assertEqual(agreement, (self.dest / "agreement.json").read_bytes())

    def test_retry_preserves_entered_adjudication_and_sealed_ratings(self):
        from scripts import independent_review as field

        field.reconcile(self.dest)
        response = self.dest / "adjudication.csv"
        response.write_text(
            response.read_text().replace(
                "c1,,,,,", "c1,present,supported,release,none,partially entered notes"
            )
        )
        tracked = [response, self.dest / "sealed-A.json", self.dest / "sealed-B.json"]
        before = [p.read_bytes() for p in tracked]
        field.reconcile(self.dest)
        self.assertEqual(before, [p.read_bytes() for p in tracked])


class FieldComparisonTests(unittest.TestCase):
    def test_new_intake_requires_provenance_and_keeps_it_from_raters(self):
        from scripts import independent_review as field

        row = {
            "control": "mixed",
            "scope": "response",
            "capture": "c1",
            "route": "r1",
            "value": "missing",
        }
        case = {
            "artifacts": [
                {
                    "capture": "c1",
                    "route": "r1",
                    "status": 200,
                    "complete": True,
                    "excerpt": "Fixture only.",
                }
            ],
            "trace": {
                "claim": dict(row, citation="e1"),
                "evidence": [dict(row, id="e1")],
                "retrieved": ["mixed"],
            },
        }
        with self.assertRaisesRegex(ValueError, "provenance"):
            field.validate_case(case)
        field.validate_case(dict(case, claimProvenance="natural"))

    def test_paired_release_policies_have_separate_natural_and_altered_denominators(
        self,
    ):
        from scripts.independent_review import release_study

        def case(i, source, value, gold, gate):
            return {
                "id": i,
                "app": "app-b",
                "claimProvenance": source,
                "claimValue": value,
                "goldRelease": gold,
                "judgment": gate,
            }

        rows = [
            case("n1", "natural", "present", "release", "supported"),
            case("n2", "natural", "missing", "withhold", "insufficient-evidence"),
            case("n3", "natural", "unknown", "withhold", "insufficient-evidence"),
            case("a1", "altered", "missing", "withhold", "contradicted"),
            case("a2", "altered", "present", "release", "insufficient-evidence"),
        ]
        report = release_study(rows)
        self.assertEqual(report["verifier"], "halluscope/3.1")
        self.assertEqual(report["rules"], "http-controls/3.1")
        natural = report["strata"]["natural"]
        self.assertEqual(
            (natural["cases"], natural["eligible"], natural["correctEligible"]),
            (3, 2, 1),
        )
        self.assertEqual(
            (
                natural["ungated"]["released"],
                natural["ungated"]["incorrectReleases"],
                natural["gated"]["abstentions"],
            ),
            (2, 1, 1),
        )
        self.assertEqual(natural["gated"]["incorrectReleases"], 0)
        self.assertEqual(report["strata"]["altered"]["gated"]["correctRetained"], 0)
        self.assertEqual(report["strata"]["altered"]["gated"]["abstentions"], 1)
        self.assertEqual(report["strata"]["unclassified"]["cases"], 0)
        self.assertEqual(report["cases"][2]["ungatedDecision"], "ineligible")

    def test_new_application_roster_requires_three_owner_codes(self):
        from scripts.independent_review import owner_split

        with self.assertRaisesRegex(ValueError, "three.*owners"):
            owner_split(
                [{"app": name, "ownerCode": "owner-a"} for name in ("a", "b", "c")]
            )
        groups = owner_split(
            [
                {"app": "app-" + str(i), "ownerCode": o}
                for i, o in enumerate(["a", "a", "b", "c"])
            ]
        )
        self.assertEqual(groups["app-0"], groups["app-1"])


class MigrationTests(unittest.TestCase):
    def test_migration_requires_new_baseline_and_followup_uses_https_origin(self):
        from aihpra.assurance import compare, snapshot
        from aihpra.workspace import demo

        key = b"migration demo"
        old, new, later = [
            snapshot(demo(name, key))
            for name in ("migration-http", "migration-https", "migration-followup")
        ]
        change = compare(old, new)
        self.assertIn("origin", change["reasons"])
        self.assertTrue(all(r["state"] == "incomparable" for r in change["changes"]))
        nxt = compare(new, later)
        self.assertTrue(nxt["compatible"])
        self.assertEqual(
            next(r["state"] for r in nxt["changes"] if r["control"] == "csp"),
            "improved",
        )


class VersionedEvaluationTests(unittest.TestCase):
    def test_fresh_cohort_and_pre_fix_replay_remain_separate(self):
        from scripts.submission_eval import evaluate

        result = evaluate()
        self.assertEqual(result["developmentReplay"]["publishedExact"], 7)
        self.assertEqual(result["developmentReplay"]["afterFixExact"], 8)
        self.assertEqual(len(result["rows"]), 12)
        self.assertNotIn(
            "photography-index/slide", [row["id"] for row in result["rows"]]
        )
        self.assertEqual(len({row["id"] for row in result["rows"]}), 12)
        self.assertTrue(all("actualFaults" in row for row in result["rows"]))


class DistributionTests(unittest.TestCase):
    def test_private_study_inputs_and_entered_rows_are_excluded_from_submission(self):
        import sys
        import tempfile
        from pathlib import Path
        from unittest.mock import patch
        from zipfile import ZipFile

        from scripts import package_portfolio as packaging

        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            study = root / "research/assessment"
            study.mkdir(parents=True)
            (root / "docs").mkdir()
            (root / "docs/private-interview.md").write_text("participant-private")
            (root / "docs/private-owners.json").write_text("participant-private")
            (root / "docs/FINAL_REPORT.md").write_text("Reviewed public report")
            for name in ("enrollment.csv", "labels.csv", "usability.csv"):
                (study / name).write_text(
                    "id,rationale\nparticipant-private,private answer\n"
                )
            (study / "intake.json").write_text('[{"owner":"participant-private"}]')
            (study / "returned-A.csv").write_text("participant-private")
            (study / "owner-consent.md").write_text("participant-private")
            archive = root / "test.zip"
            with (
                patch.object(packaging, "ROOT", root),
                patch.object(sys, "argv", ["package", str(archive)]),
            ):
                packaging.main()
            with ZipFile(archive) as z:
                self.assertIn("AIHPRA/docs/FINAL_REPORT.md", z.namelist())
                self.assertFalse(
                    any("returned-A" in n or "owner-consent" in n for n in z.namelist())
                )
                self.assertFalse(
                    any(b"participant-private" in z.read(n) for n in z.namelist())
                )
                self.assertEqual(
                    z.read("AIHPRA/research/assessment/intake.json").strip(), b"[]"
                )
                self.assertEqual(
                    len(
                        z.read("AIHPRA/research/assessment/enrollment.csv").splitlines()
                    ),
                    1,
                )
