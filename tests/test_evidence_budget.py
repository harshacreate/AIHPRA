import unittest

from aihpra.evidence_budget import (
    COSTS, BudgetPolicy, CategoricalNaiveBayes, observe, run_fixed, split_families,
)
from scripts.generate_evidence_budget import generate
from experiments.run_evidence_budget import example_cases, metrics, paired_interval


class EvidenceBudgetTests(unittest.TestCase):
    def test_scope_freshness_and_declarations_are_not_observations(self):
        case = generate(2, families=1, per_family=1)[0]
        valid = {
            "kind": "observation", "scope": case["scope"],
            "capture": case["capture"], "complete": True,
            "present": case["claim_present"],
        }
        case["evidence"]["primary"] = valid
        self.assertEqual(observe(case, "primary"), "+")
        for change in ({"scope": "other"}, {"capture": "old"},
                       {"complete": False}, {"kind": "declaration"},
                       {"present": None}):
            case["evidence"]["primary"] = {**valid, **change}
            self.assertEqual(observe(case, "primary"), "?")

    def test_group_split_is_disjoint_and_repeatable(self):
        rows = generate(42)
        a = split_families(rows, 17)
        b = split_families(rows, 17)
        self.assertEqual(a, b)
        groups = [{r["family"] for r in part} for part in a]
        self.assertFalse(groups[0] & groups[1] or groups[0] & groups[2] or groups[1] & groups[2])
        self.assertEqual(sum(map(len, a)), len(rows))

    def test_budget_and_query_boundary(self):
        rows = generate(42)
        train, _, test = split_families(rows, 17)
        policy = BudgetPolicy(train, budget=3)
        for case in test[:20]:
            queried = []
            def query(source):
                queried.append(source)
                return observe(case, source)
            result = policy.run(case["regime"], query)
            self.assertEqual(len(queried), len(set(queried)))
            self.assertLessEqual(sum(COSTS[s] for s in queried), 3)
            if result["decision"] != "abstain":
                self.assertTrue(any(v in ("+", "-") for _, v in result["trace"]))

    def test_fixed_policy_abstains_when_no_usable_evidence(self):
        result = run_fixed(lambda _: "?", budget=3)
        self.assertEqual(result["decision"], "abstain")
        self.assertLessEqual(result["cost"], 3)

    def test_metrics_count_abstentions_as_missed_support(self):
        rows = [
            {"id": str(i), "family": "f", "truth": truth, "decision": decision,
             "score": score, "cost": 1}
            for i, (truth, decision, score) in enumerate([
                (True, "support", .9), (False, "support", .8),
                (True, "abstain", .4), (False, "refute", .1),
            ])
        ]
        m = metrics(rows)
        self.assertEqual(m["coverage"], .75)
        self.assertEqual(m["support_recall"], .5)
        self.assertEqual(m["false_positive_rate"], .5)
        self.assertEqual(m["false_negative_rate"], .5)
        self.assertEqual(m["roc_auc"], .75)
        self.assertEqual(m["confusion"]["abstain_positive"], 1)
        self.assertEqual(m["confusion"]["abstain_negative"], 0)
        self.assertIsNone(paired_interval(rows, rows))

    def test_zero_budget_never_queries(self):
        policy = BudgetPolicy(generate(7, families=3, per_family=2), budget=0)
        def forbidden(_):
            self.fail("No source may be queried with zero budget.")
        self.assertEqual(policy.run("edge", forbidden)["decision"], "abstain")

    def test_examples_include_error_and_distinct_decisions(self):
        rows = [
            {"id": str(i), "family": "f", "truth": truth, "decision": decision,
             "score": .5, "cost": 1, "trace": [("primary", "+")]}
            for i, (truth, decision) in enumerate([
                (True, "support"), (False, "refute"), (True, "abstain"), (False, "support"),
            ])
        ]
        self.assertEqual({r["id"] for r in example_cases(rows)}, {"0", "1", "2", "3"})

    def test_naive_bayes_uses_only_queried_sources_and_honors_budget(self):
        train = generate(5, families=3, per_family=10)
        model = CategoricalNaiveBayes(train, order=("review", "primary", "replica", "archive"), budget=1)
        queried = []
        def query(source):
            queried.append(source)
            return "+"
        result = model.run("edge", query)
        self.assertLessEqual(result["cost"], 1)
        self.assertNotIn("review", queried)
        self.assertTrue(0 <= model.score("edge", result["trace"]) <= 1)

    def test_public_dashboard_serves_frozen_synthetic_results(self):
        from aihpra.web import app
        client = app.test_client()
        with client.get("/research/evidence-budget") as page:
            self.assertEqual(page.status_code, 200)
            self.assertIn(b"synthetic", page.data)
        with client.get("/api/research/evidence-budget") as result:
            self.assertEqual(result.status_code, 200)
            self.assertEqual(result.json["benchmark"], "AIHPRA Research Benchmark v1.0")
            self.assertEqual(result.headers["Cache-Control"], "no-store")
