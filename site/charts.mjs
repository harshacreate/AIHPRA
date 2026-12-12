import { esc } from "./shared.mjs";

// Fixed categories keep an unknown or older record visible in the denominator.
const outcomes = [
  ["observed", "Observed", "#345b94"],
  ["review", "Needs review", "#ad5c22"],
  ["unassessed", "Unassessed", "#787583"],
];
const coverage = [
  ["assessed", "Assessed", "#426d7d"],
  ["inapplicable", "Inapplicable", "#88745b"],
  ["unassessed", "Unassessed", "#787583"],
];
const judgments = [
  ["supported", "Supported", "#286d63"],
  ["contradicted", "Contradicted", "#b33f46"],
  ["insufficient-evidence", "Insufficient evidence", "#84688f"],
  ["out-of-scope", "Out of scope", "#747180"],
  ["conflicting-evidence", "Conflicting evidence", "#956529"],
];
const changes = [
  ["improved", "Improved", "#286d63"],
  ["regressed", "Regressed", "#b33f46"],
  ["persistent", "Still needs review", "#ad5c22"],
  ["unchanged", "Unchanged", "#476795"],
  ["new", "New observation", "#746494"],
  ["unassessed", "Unassessed", "#787583"],
  ["incomparable", "Incomparable", "#69535f"],
];

function counts(title, records, categories, value) {
  const rows = categories.map(([key, label, color]) => ({
    key,
    label,
    color,
    count: 0,
  }));
  const unrecorded = {
    key: "unrecorded",
    label: "Unrecorded",
    color: "#5f626d",
    count: 0,
  };
  for (const record of records)
    (rows.find((row) => row.key === value(record)) || unrecorded).count++;
  if (unrecorded.count) rows.push(unrecorded);
  return { title, rows, total: records.length };
}

export function assessmentSeries(report) {
  const checks = report.checks || [];
  return [
    counts("Control observations", checks, outcomes, (c) => c.status),
    counts("Assessment coverage", checks, coverage, (c) => c.coverage),
    counts("Evidence judgments", checks, judgments, (c) => c.audit?.judgment),
  ];
}

export function comparisonSeries(comparison) {
  return counts(
    "Changes since baseline",
    comparison.changes || [],
    changes,
    (c) => c.state,
  );
}

const formatter = new Intl.NumberFormat("en", {
  style: "percent",
  maximumFractionDigits: 1,
});
const percent = (n, total) => (total ? formatter.format(n / total) : "—");

// The visible legend is the accessible text equivalent, including zero counts.
function legend(series) {
  return `<ul class="data-legend">${series.rows.map((r) => `<li><svg aria-hidden="true" width="10" height="10" viewBox="0 0 10 10"><rect x="0" y="0" width="10" height="10" rx="2" fill="${r.color}"/></svg><span>${esc(r.label)}</span><strong>${r.count}</strong><small>${percent(r.count, series.total)}</small></li>`).join("")}</ul>`;
}

function donut(series) {
  if (!series.total)
    return '<p class="chart-empty">No checks in this capture.</p>';
  const circumference = 2 * Math.PI * 42;
  let offset = 0;
  const arcs = series.rows
    .filter((r) => r.count)
    .map((r) => {
      const length = (circumference * r.count) / series.total;
      const arc = `<circle cx="60" cy="60" r="42" fill="none" stroke="${r.color}" stroke-width="15" stroke-dasharray="${length} ${circumference - length}" stroke-dashoffset="${-offset}" transform="rotate(-90 60 60)"/>`;
      offset += length;
      return arc;
    });
  return `<svg class="ring-plot" width="144" height="144" viewBox="0 0 120 120" aria-hidden="true">${arcs.join("")}<text x="60" y="60" text-anchor="middle" font-size="27" font-weight="650" fill="#292738">${series.total}</text><text x="60" y="76" text-anchor="middle" font-size="10" fill="#525061">checks</text></svg>`;
}

function stack(series) {
  if (!series.total)
    return '<p class="chart-empty">No observations recorded.</p>';
  let offset = 0;
  const rectangles = series.rows
    .filter((r) => r.count)
    .map((r) => {
      const w = (100 * r.count) / series.total;
      const rect = `<rect x="${offset}" y="0" width="${w}" height="12" fill="${r.color}"/>`;
      offset += w;
      return rect;
    });
  return `<svg class="stack-plot" width="100%" height="12" viewBox="0 0 100 12" preserveAspectRatio="none" aria-hidden="true">${rectangles.join("")}</svg>`;
}

function figure(s, description, ring = false) {
  return `<figure class="data-figure"><figcaption>${esc(s.title)}</figcaption><p class="chart-note">${esc(description)}</p>${ring ? donut(s) : stack(s)}${legend(s)}</figure>`;
}

export function renderAssessmentCharts(report) {
  const [controls, scope, judged] = assessmentSeries(report);
  return `<section class="capture-visuals" aria-label="Capture summary charts"><h2>Capture summary</h2><p class="chart-note">All ${controls.total} checks in this capture. Filtering the ledger leaves these totals unchanged.</p><div class="data-grid">${figure(controls, "What the response showed", true)}${figure(scope, "Where the rules could decide")}${figure(judged, "Whether each claim follows from its evidence")}</div></section>`;
}

export function renderComparisonChart(comparison) {
  return figure(
    comparisonSeries(comparison),
    "One outcome per control across the two captures.",
  );
}

export function chartMarkdown(report) {
  const series = assessmentSeries(report);
  if (report.comparison && report.comparison.current === report.id)
    series.push(comparisonSeries(report.comparison));
  return series
    .map(
      (s) =>
        `### ${s.title}\n\n| Outcome | Count | Share of ${s.total} |\n|---|---:|---:|\n${s.rows.map((r) => `| ${r.label} | ${r.count} | ${percent(r.count, s.total)} |`).join("\n")}`,
    )
    .join("\n\n");
}

export function benchmarkSeries(result) {
  const methods = [
    ["citation-match", "Citation match"],
    ["structured", "Halluscope structured"],
    ["without-scope-context", "Without scope or context checks"],
    ["without-critic", "Without critic"],
    ["nli-only", "Advisory NLI"],
    ["combined", "Combined challenge"],
  ];
  return methods.flatMap(([key, label]) => {
    const v = result.claims?.[key]?.classes?.supported;
    return v
      ? [
          {
            key,
            label,
            kept: v.tp,
            good: v.tp + v.fn,
            badReleased: v.fp,
            bad: v.fp + v.tn,
          },
        ]
      : [];
  });
}

function rateBar(n, d, color) {
  if (!d) return '<span class="chart-note">No eligible cases</span>';
  return `<div class="rate-bar"><svg width="100%" height="9" viewBox="0 0 100 9" preserveAspectRatio="none" aria-hidden="true"><rect width="100" height="9" fill="#ecebf0"/><rect width="${(100 * n) / d}" height="9" fill="${color}"/></svg><span>${n}/${d} · ${percent(n, d)}</span></div>`;
}

export function renderBenchmarkCharts(result) {
  const rows = benchmarkSeries(result);
  if (!rows.length) return "<p>No challenge data available.</p>";
  return `<figure class="data-figure benchmark-plot"><figcaption>What each verifier accepts</figcaption><p class="chart-note">Structured challenge records. Each bar runs from 0% to 100%. The two columns use different reference groups.</p><table><thead><tr><th scope="col">Method</th><th scope="col">Supported claims retained</th><th scope="col">Unsupported claims accepted</th></tr></thead><tbody>${rows.map((r) => `<tr><th scope="row">${esc(r.label)}</th><td>${rateBar(r.kept, r.good, "#286d63")}</td><td>${rateBar(r.badReleased, r.bad, "#ad5c22")}</td></tr>`).join("")}</tbody></table></figure>`;
}

export function renderRecentChart(reports) {
  if (!reports.length) return "";
  return `<figure class="data-figure session-chart"><figcaption>Review workload by capture</figcaption><p class="chart-note">Latest ${Math.min(4, reports.length)} session captures. Each row has its own scope.</p>${reports
    .slice(0, 4)
    .map((r) => {
      const s = assessmentSeries(r)[0];
      return `<div class="capture-strip"><a href="#report/${encodeURIComponent(r.id)}">${esc(r.origin)} · ${esc(r.id.slice(-6))}</a>${stack(s)}<small>${s.rows.map((x) => x.count + " " + esc(x.label.toLowerCase())).join(" · ")}</small></div>`;
    })
    .join("")}</figure>`;
}
