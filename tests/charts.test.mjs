import test from "node:test";
import assert from "node:assert/strict";
import {
  assessmentSeries,
  comparisonSeries,
  benchmarkSeries,
  renderAssessmentCharts,
  chartMarkdown,
  renderBenchmarkCharts,
} from "../site/charts.mjs";

test("one denominator per capture, separate evidence and coverage outcomes", () => {
  const report = {
    checks: [
      {
        status: "review",
        audit: { judgment: "supported" },
        coverage: "assessed",
      },
      {
        status: "unassessed",
        audit: { judgment: "out-of-scope" },
        coverage: "unassessed",
      },
      {
        status: "unassessed",
        audit: { judgment: "insufficient-evidence" },
        coverage: "inapplicable",
      },
    ],
  };
  const s = assessmentSeries(report);
  assert.deepEqual(
    s.map((x) => x.rows.reduce((n, r) => n + r.count, 0)),
    [3, 3, 3],
  );
  assert.equal(s[0].rows.find((x) => x.label === "Needs review").count, 1);
  assert.equal(s[2].rows.find((x) => x.label === "Supported").count, 1);
  assert.match(chartMarkdown(report), /Inapplicable \| 1/);
  assert.match(renderAssessmentCharts(report), /<svg/);
});
test("empty, legacy and incompatible outcomes stay visible", () => {
  assert.doesNotMatch(
    renderAssessmentCharts({ checks: [] }),
    /NaN|Infinity|<circle/,
  );
  const legacy = assessmentSeries({
    checks: [{ status: "observed", audit: { verdict: "unresolved" } }],
  });
  assert.equal(legacy[1].rows.find((x) => x.label === "Unrecorded").count, 1);
  assert.equal(legacy[2].rows.find((x) => x.label === "Unrecorded").count, 1);
  const series = comparisonSeries({
    changes: [{ state: "incomparable" }, { state: "unassessed" }],
  });
  assert.equal(series.rows.find((x) => x.label === "Improved").count, 0);
  assert.equal(series.rows.find((x) => x.label === "Incomparable").count, 1);
});
test("benchmark axes retain the actual denominators including unavailable judgments", () => {
  const r = {
    claims: {
      structured: {
        n: 5,
        classes: { supported: { tp: 2, fp: 1, fn: 1, tn: 1 } },
      },
      "nli-only": {
        n: 5,
        classes: { supported: { tp: 0, fp: 0, fn: 3, tn: 2 } },
      },
    },
  };
  const [row] = benchmarkSeries(r);
  assert.deepEqual(
    [row.kept, row.good, row.badReleased, row.bad],
    [2, 3, 1, 2],
  );
  assert.match(renderBenchmarkCharts(r), /2\/3/);
  assert.match(
    renderBenchmarkCharts({
      claims: {
        structured: {
          n: 0,
          classes: { supported: { tp: 0, fp: 0, fn: 0, tn: 0 } },
        },
      },
    }),
    /No eligible cases/,
  );
});
