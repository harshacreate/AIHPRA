import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts import case_parity
from scripts import distinction_study as study
from scripts import independent_review as field


class DistinctionTests(unittest.TestCase):
    def test_first_differing_case(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            (base / "one.csv").write_text("id,method,outcome\n12,nli,yes\n")
            (base / "two.csv").write_text("id,method,outcome\n12,nli,no\n")
            with self.assertRaisesRegex(ValueError, "12.*nli.*outcome"):
                case_parity.compare_table(base / "one.csv", base / "two.csv")

    def test_runner_scores_preserve_labels_and_decision_thresholds(self):
        with tempfile.TemporaryDirectory() as tmp:
            reference = Path(tmp) / "language.csv"
            actual = Path(tmp) / "result.csv"

            def write(path, score, label="entailment"):
                path.write_text(f"label,score\n{label},{score}\n")

            write(reference, "0.9865")
            write(actual, "0.9869")
            with self.assertRaisesRegex(ValueError, "score"):
                case_parity.compare_table(reference, actual)
            case_parity.compare_table(reference, actual, cross_platform=True)
            for score, label in [("0.9900", "entailment"), ("0.9865", "neutral"),
                                 ("nan", "entailment")]:
                write(actual, score, label)
                with self.assertRaises(ValueError):
                    case_parity.compare_table(reference, actual, cross_platform=True)
            for cutoff in (0.70, 0.80, 0.90, 0.95):
                write(reference, cutoff)
                write(actual, cutoff - 0.0001)
                with self.assertRaisesRegex(ValueError, "score"):
                    case_parity.compare_table(reference, actual, cross_platform=True)

    def test_comparison_protocol(self):
        rows = study.transitions()
        self.assertEqual(len({r["control"] for r in rows}), 9)
        self.assertEqual(len(rows), 45)
        self.assertTrue(all(r["expected"] == r["actual"] for r in rows))
        tls = next(r for r in rows if r["id"] == "tls-repair")
        self.assertEqual((tls["underlying"], tls["actual"]), ("repair", "incomparable"))

    def test_viva_panel_uses_the_recorded_case_and_holdout(self):
        from aihpra.web import app, distinction_viva

        with app.app_context():
            result = distinction_viva().get_json()
        self.assertEqual(result["docker"]["id"], 240)
        self.assertFalse(result["macos"]["combinedReleased"])
        self.assertEqual(result["methods"]["structured"]["exactFaults"], 7)

    def test_reserved_families_have_one_row_per_frozen_case(self):
        from scripts.capstone_eval import DATA

        groups = json.loads((DATA / "application-groups.json").read_text())["groups"]
        expected = {
            g["id"] + r["route"]: r["referenceJudgment"]
            for g in groups
            if g["split"] == "test"
            for r in g["routes"]
        }
        cases = study.family_holdout()
        self.assertEqual(len(cases), 8)
        self.assertEqual({c["id"]: c["judgment"] for c in cases}, expected)
        self.assertEqual(len({c["id"].split("/")[0] for c in cases}), 4)

    def test_split_is_grouped_order_independent(self):
        apps = ["app-1", "app-2", "app-3", "app-4"]
        self.assertEqual(field.split_apps(apps), field.split_apps(reversed(apps)))
        self.assertEqual(set(field.split_apps(apps).values()), {"test", "development"})

    def test_undefined_agreement_and_abstentions(self):
        self.assertIsNone(field.agreement([], [])["kappa"])
        self.assertIsNone(field.agreement(["release"], ["release"])["kappa"])
        self.assertAlmostEqual(field.agreement(["a", "b"], ["b", "a"])["kappa"], -1)
        rows = [
            {
                "judgment": "unavailable",
                "gold": "supported",
                "release": "release",
                "faults": None,
                "goldFaults": [],
            }
        ]
        self.assertEqual(field.metrics(rows)["unavailable"], 1)
        self.assertEqual(field.metrics(rows)["abstained"], 0)
        self.assertIsNone(field.metrics(rows)["exactFaults"])

    def test_incomplete_labels_never_unlock_predictions(self):
        with self.assertRaises(ValueError):
            field.parse_label({"id": "x", "release": "withhold"})

    def test_blinded_pack_to_adjudicated_held_out_score(self):
        # Generated records exist only in this temporary regression test.
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            receipts = root / "consents"
            receipts.mkdir()
            apps = []
            for i in range(4):
                name = f"app-{i}"
                receipt = b"Automated test fixture only."
                (receipts / (name + ".txt")).write_bytes(receipt)
                row = {
                    "control": "csp",
                    "scope": "response",
                    "capture": "c1",
                    "route": "r1",
                    "value": "present",
                }
                trace = {
                    "claim": dict(row, citation="e1"),
                    "evidence": [dict(row, id="e1")],
                    "retrieved": ["csp"],
                }
                artifact = {
                    "capture": "c1",
                    "route": "r1",
                    "status": 200,
                    "complete": True,
                    "excerpt": f"Fixture {i}: enforcing CSP header.",
                }
                apps.append(
                    {
                        "app": name,
                        "ownerCode": "owner-" + str(i),
                        "ownerAuthorized": True,
                        "redactionReviewed": True,
                        "receiptSha256": hashlib.sha256(receipt).hexdigest(),
                        "cases": [
                            {
                                "artifacts": [artifact],
                                "trace": trace,
                                "claimProvenance": "natural",
                            }
                        ],
                    }
                )
            intake = root / "intake.json"
            intake.write_text(json.dumps(apps))
            dest = root / "pack"
            rows = field.prepare(intake, dest)
            held = {r["id"] for r in rows if r["split"] == "test"}
            for seat in ("A", "B"):
                packet = field.read(dest / seat / "cases.json")
                self.assertEqual(set(packet[0]), {"id", "artifacts", "trace"})
                self.assertFalse(any("split" in c or "judgment" in c for c in packet))
                responses = [
                    {
                        "id": c["id"],
                        "evidence_value": "present",
                        "judgment": "supported",
                        "release": "release",
                        "faults": "none",
                        "rationale": "c1 in the test fixture",
                    }
                    for c in packet
                ]
                if seat == "B":
                    disputed = next(r for r in responses if r["id"] in held)
                    disputed.update(
                        evidence_value="unknown",
                        judgment="insufficient-evidence",
                        release="withhold",
                        faults="insufficient_evidence",
                    )
                path = root / (seat + ".csv")
                field.sheet(path, responses)
                if seat == "B":
                    with self.assertRaisesRegex(ValueError, "distinct reviewers"):
                        field.seal(dest, seat, "reviewer-A", path)
                field.seal(dest, seat, "reviewer-" + seat, path)
            field.reconcile(dest)
            agreement = field.read(dest / "agreement.json")
            self.assertEqual(agreement["dimensions"]["all"]["release"]["agreed"], 3)
            self.assertEqual(agreement["dimensions"]["test"]["release"]["n"], 2)
            with (
                patch.object(
                    field, "predictions", side_effect=AssertionError("early unblinding")
                ),
                self.assertRaises(ValueError),
            ):
                field.score(dest, "adjudicator")
            disputed = agreement["disagreements"][0]["A"]
            disputed.update(
                faults="none", rationale="Fixture adjudication: c1 supports this claim."
            )
            (dest / "adjudication.csv").unlink()
            field.sheet(dest / "adjudication.csv", [disputed])
            field.score(dest, "adjudicator")
            from scripts import fieldwork

            report = fieldwork.field_report(dest)
            self.assertIn("2/2", report)
            self.assertIn("Pending", report)
            self.assertIn("| nli-only |", report)
            self.assertIn("| citation-match |", report)
            self.assertIn("Exact fault sets", report)
            self.assertNotIn("reviewer-A", report)
            self.assertNotIn("c1 in the test fixture", report)
            self.assertNotIn(next(iter(held)), report)
            result = field.read(dest / "test-results.json")
            study = field.read(dest / "release-study-v2.json")
            self.assertEqual({r["id"] for r in study["cases"]}, held)
            self.assertEqual(study["strata"]["natural"]["correctEligible"], 2)
            self.assertEqual(len(result["methods"]), 4)
            self.assertEqual({r["id"] for r in result["cases"]}, held)
            self.assertEqual(result["methods"]["structured"]["supportedRetained"], 2)
            altered = field.read(dest / "sealed-A.json")
            altered["reviewer"] = "changed"
            (dest / "sealed-A.json").write_text(json.dumps(altered))
            with self.assertRaisesRegex(ValueError, "Sealed packet changed"):
                field.paired(dest)
