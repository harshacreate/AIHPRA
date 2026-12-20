"""Offline, budgeted review of scoped observations. No network or model calls."""

from functools import lru_cache
from collections import Counter
import random
from typing import Callable, TypedDict

SOURCES = ("primary", "replica", "archive", "review")
COSTS = dict(zip(SOURCES, (2, 1, 1, 3)))
OUTCOMES = ("+", "-", "?")
EMPTY = ("",) * len(SOURCES)
WRONG_COST = 12.0
ABSTAIN_COST = 1.0
QUERY_COST = 0.035


class Observation(TypedDict):
    kind: str
    scope: str
    capture: str
    complete: bool
    present: bool | None


class Case(TypedDict):
    id: str
    family: str
    regime: str
    scope: str
    capture: str
    claim_present: bool
    truth_present: bool
    evidence: dict[str, Observation]


class DecisionResult(TypedDict):
    decision: str
    trace: list[tuple[str, str]]
    cost: int


Query = Callable[[str], str]


def observe(case: Case, source: str) -> str:
    """Project a recorded observation to support, contradiction or unusable."""
    evidence = case["evidence"][source]
    if (
        evidence.get("kind") != "observation"
        or evidence.get("scope") != case["scope"]
        or evidence.get("capture") != case["capture"]
        or evidence.get("complete") is not True
        or type(evidence.get("present")) is not bool
    ):
        return "?"
    return "+" if evidence["present"] == case["claim_present"] else "-"


def split_families(rows: list[Case], seed: int = 17) -> tuple[list[Case], ...]:
    families = sorted({row["family"] for row in rows})
    if len(families) < 3:
        raise ValueError("At least three independent families are required.")
    random.Random(seed).shuffle(families)
    n_test = max(1, len(families) // 6)
    n_validation = max(1, len(families) // 6)
    groups = (
        set(families[n_test + n_validation:]),
        set(families[n_test:n_test + n_validation]),
        set(families[:n_test]),
    )
    return tuple([r for r in rows if r["family"] in group] for group in groups)


def _result(decision: str, trace: list[tuple[str, str]]) -> DecisionResult:
    return {"decision": decision, "trace": trace,
            "cost": sum(COSTS[source] for source, _ in trace)}


def run_fixed(query: Query, budget: int = 5,
              order: tuple[str, ...] = ("archive", "replica", "primary", "review")) -> DecisionResult:
    trace = []
    spent = 0
    for source in order:
        if spent + COSTS[source] > budget:
            continue
        outcome = query(source)
        trace.append((source, outcome))
        spent += COSTS[source]
        if outcome in ("+", "-"):
            return _result("support" if outcome == "+" else "refute", trace)
    return _result("abstain", trace)


class BudgetPolicy:
    """Finite-horizon empirical decision policy fitted on training families only."""

    def __init__(self, training, budget=5, min_count=12, confidence=0.90, use_regime=True):
        if not 0 <= budget <= sum(COSTS.values()):
            raise ValueError("Budget must be between zero and total source cost.")
        if min_count < 1 or not 0.5 < confidence < 1:
            raise ValueError("Invalid policy parameters.")
        self.budget = budget
        self.min_count = min_count
        self.confidence = confidence
        self.use_regime = use_regime
        self.rows = tuple(
            (r["regime"] if use_regime else "all", r["truth_present"] == r["claim_present"],
             tuple(observe(r, s) for s in SOURCES))
            for r in training
        )
        if not self.rows:
            raise ValueError("Training rows are required.")
        # Keep cached states local to this fitted policy.
        self._matching = lru_cache(maxsize=None)(self._matching)
        self._action = lru_cache(maxsize=None)(self._action)

    def _matching(self, regime, history):
        def matches(row):
            return all(not value or value == row[2][i]
                       for i, value in enumerate(history))
        pooled = [row for row in self.rows if matches(row)]
        local = [row for row in pooled if row[0] == regime]
        return tuple(local if len(local) >= self.min_count else pooled)

    def _action(self, regime, history, remaining):
        rows = self._matching(regime, history)
        n = len(rows)
        # A Beta(1,1) posterior mean is used as a routing heuristic, not a guarantee.
        p = (sum(row[1] for row in rows) + 1) / (n + 2)
        signs = set(history) & {"+", "-"}
        options = [(ABSTAIN_COST, "abstain")]
        if n >= self.min_count and len(signs) == 1:
            if "+" in signs and p >= self.confidence:
                options.append((WRONG_COST * (1 - p), "support"))
            if "-" in signs and p <= 1 - self.confidence:
                options.append((WRONG_COST * p, "refute"))
        for i, source in enumerate(SOURCES):
            if history[i] or COSTS[source] > remaining:
                continue
            counts = [sum(row[2][i] == value for row in rows) for value in OUTCOMES]
            # Small symmetric smoothing keeps unseen outcomes possible.
            expected = QUERY_COST * COSTS[source]
            for value, count in zip(OUTCOMES, counts):
                next_history = history[:i] + (value,) + history[i + 1:]
                future, _ = self._action(regime, next_history, remaining - COSTS[source])
                expected += (count + 0.5) / (n + 1.5) * future
            options.append((expected, source))
        return min(options, key=lambda item: item[0])

    def run(self, regime: str, query: Query) -> DecisionResult:
        regime = regime if self.use_regime else "all"
        history = EMPTY
        trace = []
        remaining = self.budget
        while True:
            _, action = self._action(regime, history, remaining)
            if action not in SOURCES:
                return _result(action, trace)
            outcome = query(action)
            if outcome not in OUTCOMES:
                raise ValueError("Invalid observation outcome.")
            i = SOURCES.index(action)
            history = history[:i] + (outcome,) + history[i + 1:]
            trace.append((action, outcome))
            remaining -= COSTS[action]

    def score(self, regime: str, trace: list[tuple[str, str]]) -> float:
        history = list(EMPTY)
        for source, outcome in trace:
            history[SOURCES.index(source)] = outcome
        rows = self._matching(regime if self.use_regime else "all", tuple(history))
        return (sum(row[1] for row in rows) + 1) / (len(rows) + 2)


class CategoricalNaiveBayes:
    """Conventional conditional-independence baseline over queried outcomes."""

    def __init__(self, training, order=SOURCES, budget=5, confidence=0.90):
        if not training or set(order) != set(SOURCES) or len(order) != len(SOURCES):
            raise ValueError("Training and a complete source order are required.")
        if not 0 <= budget <= sum(COSTS.values()) or not 0.5 < confidence < 1:
            raise ValueError("Invalid baseline parameters.")
        self.order, self.budget, self.confidence = order, budget, confidence
        self.counts = Counter()
        self.classes = Counter()
        for row in training:
            truth = row["truth_present"] == row["claim_present"]
            self.classes[truth] += 1
            for source in SOURCES:
                self.counts[truth, source, observe(row, source)] += 1

    def score(self, regime, trace):
        weights = []
        for truth in (False, True):
            weight = self.classes[truth] + 1
            for source, outcome in trace:
                weight *= (self.counts[truth, source, outcome] + 1) / (self.classes[truth] + 3)
            weights.append(weight)
        return weights[1] / sum(weights)

    def run(self, regime: str, query: Query) -> DecisionResult:
        trace, spent = [], 0
        for source in self.order:
            if spent + COSTS[source] > self.budget:
                continue
            outcome = query(source)
            if outcome not in OUTCOMES:
                raise ValueError("Invalid observation outcome.")
            trace.append((source, outcome))
            spent += COSTS[source]
            signs = {value for _, value in trace} & {"+", "-"}
            if len(signs) > 1:
                break
            p = self.score(regime, trace)
            if signs == {"+"} and p >= self.confidence:
                return _result("support", trace)
            if signs == {"-"} and p <= 1 - self.confidence:
                return _result("refute", trace)
        return _result("abstain", trace)
