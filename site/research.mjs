const $ = (id) => document.getElementById(id);
const labels = {
  fixed_order: "Fixed order", trained_static: "Trained static",
  naive_bayes: "Categorical Naive Bayes",
  adaptive: "Adaptive", adaptive_no_regime: "Adaptive, no regime",
  full_consensus: "Full consensus",
};
const number = (n, digits = 2) => n == null ? "—" : n.toFixed(digits);
const percent = (n) => n == null ? "—" : `${(100 * n).toFixed(1)}%`;
let report;

function renderMatrix() {
  if (!report) return;
  const m = report.test[$("policy").value];
  const c = m.confusion;
  $("matrix").replaceChildren();
  for (const values of [["Support true", c.tp, c.fn_decided, c.abstain_positive],
    ["Support false", c.fp, c.tn_decided, c.abstain_negative]]) {
    const row = document.createElement("tr");
    values.forEach((value, index) => {
      const cell = document.createElement(index ? "td" : "th");
      if (!index) cell.scope = "row";
      cell.textContent = value; row.append(cell);
    });
    $("matrix").append(row);
  }
  $("metrics").textContent = `Support F1 ${number(m.support_f1, 3)} · ROC-AUC ${number(m.roc_auc, 3)} · Brier ${number(m.brier, 3)} · ECE ${number(m.ece_10, 3)}`;
}

function renderExample() {
  if (!report) return;
  const e = report.example_cases.find((item) => item.id === $("example").value);
  if (!e) return;
  const trace = e.trace.map(([source, outcome]) => `${source} ${outcome}`).join(", ") || "none";
  $("explanation").textContent = `Decision ${e.decision} · claim ${e.truth ? "true" : "false"} · estimated support ${number(e.score, 3)} · cost ${e.cost}. Queried outcomes ${trace}. + means agreement, − contradiction, ? unusable.`;
}

function addOption(select, value, label) {
  const option = document.createElement("option");
  option.value = value; option.textContent = label; select.append(option);
}

function renderSensitivity() {
  if (!report) return;
  const key = `budget=${$("budget").value},confidence=${$("confidence").value}`;
  const m = report.sensitivity[key];
  $("sensitivity").textContent = `Coverage ${percent(m.coverage)} · ${m.wrong_decisions} wrong decisions · mean cost ${number(m.mean_query_cost)} · mean loss ${number(m.mean_loss, 3)}`;
}

function render(data) {
  report = data;
  $("policies").replaceChildren();
  $("policy").replaceChildren();
  $("example").replaceChildren();
  for (const [key, label] of Object.entries(labels)) {
    addOption($("policy"), key, label);
    const m = data.test[key];
    const row = document.createElement("tr");
    const name = document.createElement("th");
    name.scope = "row"; name.textContent = label; row.append(name);
    const coverage = document.createElement("td");
    const meter = document.createElement("meter");
    meter.min = 0; meter.max = 1; meter.value = m.coverage;
    meter.setAttribute("aria-label", `${label} coverage`);
    coverage.append(meter, document.createTextNode(percent(m.coverage)));
    row.append(coverage);
    for (const value of [m.wrong_decisions, number(m.mean_query_cost), number(m.mean_loss, 3)]) {
      const cell = document.createElement("td"); cell.textContent = value; row.append(cell);
    }
    $("policies").append(row);
  }
  for (const item of data.example_cases) addOption($("example"), item.id, item.id);
  $("policy").value = "adaptive";
  renderMatrix();
  renderExample();
  const ci = data.adaptive_minus_static_loss;
  $("interval").textContent = ci
    ? `Adaptive minus trained-static mean loss ${number(ci.difference, 3)}. Family bootstrap interval ${number(ci.lower, 3)} to ${number(ci.upper, 3)} across ${ci.families} test families.`
    : "A family interval is unavailable.";
  $("errors").replaceChildren();
  for (const error of data.adaptive_errors) {
    const item = document.createElement("li");
    item.textContent = `${error.id}: ${error.decision}; queried ${error.trace.map(([s, v]) => `${s} ${v}`).join(", ")}.`;
    $("errors").append(item);
  }
  if (!data.adaptive_errors.length) {
    const item = document.createElement("li"); item.textContent = "No adaptive decision errors in this test split.";
    $("errors").append(item);
  }
  renderSensitivity();
  $("content").hidden = false;
  $("status").textContent = `${data.test.adaptive.n} synthetic test cases · ${data.families.test} families`;
  $("retry").hidden = true;
}

async function load() {
  $("status").textContent = "Loading frozen results…";
  try {
    const response = await fetch("/api/research/evidence-budget");
    if (!response.ok) throw new Error("Results unavailable");
    render(await response.json());
  } catch {
    $("status").textContent = "Research results could not be loaded.";
    $("retry").hidden = false;
  }
}
$("budget").addEventListener("change", renderSensitivity);
$("policy").addEventListener("change", renderMatrix);
$("example").addEventListener("change", renderExample);
$("confidence").addEventListener("change", renderSensitivity);
$("retry").addEventListener("click", load);
$("theme").addEventListener("click", () => {
  const root = document.documentElement;
  const dark = root.dataset.theme === "dark" ||
    (!root.dataset.theme && matchMedia("(prefers-color-scheme: dark)").matches);
  root.dataset.theme = dark ? "light" : "dark";
});
load();
