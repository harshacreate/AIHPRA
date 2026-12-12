import { renderComparisonChart, renderAssessmentCharts } from "./charts.mjs";
import { api, esc, title, saveFile } from "./shared.mjs";

import { configLab, capstonePanel } from "./config-lab.mjs";

const select = (root, css) => root.querySelector(css);
const json = (value) => esc(JSON.stringify(value, null, 2));
const action = (id, label) =>
  `<button type="button" class="secondary" id="${id}">${label}</button>`;
const message = (node, err) => {
  node.textContent = err.message;
};

export async function projects(main, storeReport) {
  main.innerHTML =
    title(
      "Projects and comparisons",
      "Promote a redacted baseline to compare later captures of the same deployment.",
    ) +
    `<section class="card"><h2>Atlas release review</h2><p class="sub">Use three local response fixtures to review a missing policy, a repaired release and a missing route.</p><div class="actions">${action("before", "Assess original")}${action("after", "Assess repaired release")}${action("lost", "Assess missing route")}</div><p role="status" class="sub"></p></section><section class="card section"><h2>HTTP to HTTPS migration</h2><p class="sub">Review the origin change, then establish a baseline for the HTTPS release. The Atlas repair and missing-route fixtures above remain available.</p><div class="actions">${action("migration-study", "Compare HTTP with HTTPS")}${action("migration-https", "Assess new HTTPS baseline")}${action("migration-followup", "Assess later HTTPS release")}</div><p id="migration-result" role="status" class="sub"></p></section><section class="card section"><h2>Saved baselines</h2><p class="sub">One current baseline and up to three prior revisions per origin, retained for 30 days.</p><div id="projects-list" role="status">Loading projects…</div></section>`;
  const root = main.firstElementChild;
  for (const stage of ["before", "after", "lost", "migration-https", "migration-followup"])
    select(main, "#" + stage).onclick = async (e) => {
      const button = e.currentTarget;
      button.disabled = true;
      try {
        const report = await api("fixture/" + stage);
        if (root.isConnected) storeReport(report);
      } catch (err) {
        message(select(button.closest("section"), "[role=status]"), err);
      } finally {
        button.disabled = false;
      }
    };
  select(main, "#migration-study").onclick = async () => {
    const out = select(main, "#migration-result");
    try {
      const result = await api("fixture/migration-study");
      const withheld = result.changes.filter(row => row.state === "incomparable").length;
      out.textContent = `${result.beforeCapture.context.origin} → ${result.afterCapture.context.origin}. ${withheld} controls are incomparable. Keep the HTTP findings open. Choose Assess new HTTPS baseline, review that response and select Promote baseline. Then assess the later HTTPS release and compare it with the saved HTTPS baseline.`;
    } catch (err) {
      message(out, err);
    }
  };
  const box = select(main, "#projects-list");
  async function refresh() {
    const data = await api("projects");
    box.innerHTML =
      data.projects
        .map(
          ({ project, baseline, history }) =>
            `<details class="finding"><summary>${esc(project)}</summary><div class="details"><p>${esc(baseline.id)} · ${esc(baseline.time)}</p><p>Prior revisions: ${esc((history || []).map((h) => h.time).join(", ") || "none")}</p><p>Stored evidence replay uses the selected baseline’s sanitized observation.</p><label>Control <select class="stored-control">${Object.keys(
              baseline.observations,
            )
              .map((k) => `<option>${esc(k)}</option>`)
              .join(
                "",
              )}</select></label><div class="actions"><button class="secondary stored">Replay stored claim</button><button class="secondary remove">Remove baseline</button></div><p role="status"></p></div></details>`,
        )
        .join("") ||
      "<p>No baseline saved. Open an assessment and choose Promote baseline.</p>";
    box.querySelectorAll("details").forEach((node, i) => {
      const { project, baseline } = data.projects[i],
        out = select(node, "[role=status]");
      select(node, ".stored").onclick = async () => {
        try {
          const t = baseline.observations[select(node, "select").value].trace;
          const r = await api("audit", t);
          out.textContent = r.judgment + " · " + r.reason;
        } catch (err) {
          message(out, err);
        }
      };
      select(node, ".remove").onclick = async () => {
        try {
          await api("projects/remove", { project });
          await refresh();
        } catch (err) {
          message(out, err);
        }
      };
    });
  }
  try {
    await refresh();
  } catch (err) {
    message(box, err);
  }
}

export function reportTools(main, r) {
  if (r.schema !== "assurance/2") return;
  const header = select(main, ".report-actions");
  const scope = document.createElement("details");
  scope.className = "card section";
  scope.innerHTML = `<summary>Scope, workers and ASVS coverage</summary><p>Single response · ${esc(r.context.media)} · ${esc(r.context.authentication)} · source route ${esc(r.context.routeKey)}</p><ul>${r.agents.map((a) => `<li>${esc(a.name)} · ${esc(a.state)} · ${a.controls} controls</li>`).join("")}</ul><p>ASVS 5.0.0 contains 345 requirements. Seven requirements have partial mappings in this version. All other requirements are unassessed. No whole-site requirement is established by a single capture.</p><ul>${r.checks
    .filter((c) => c.mapping.asvs)
    .map(
      (c) =>
        `<li>${esc(c.mapping.asvs)} · ${esc(c.title)} · ${esc(c.mapping.coverage)} ${esc(c.mapping.wstg || "")}</li>`,
    )
    .join(
      "",
    )}</ul><p>Released claims ${r.releaseManifest?.released.length ?? "unknown"} · withheld ${r.releaseManifest?.withheld.length ?? "unknown"}. Rule ${esc(r.versions.rules)} · corpus ${esc(r.versions.corpus)}.</p><p>HTTP status ${r.httpStatus}. CORS declaration observed: ${r.coverageManifest?.cors.declarationObserved ? "yes" : "no"}. CORS enforcement unassessed.</p>`;
  select(main, "#ledger").before(scope);

  const box = document.createElement("section");
  box.className = "card section";
  box.innerHTML = `<h2>Release comparison</h2><p class="sub">Compare this capture to your chosen baseline. Promotion stores only sanitized observations and structured traces.</p><div class="actions"><label>Comparison baseline <select id="baseline-revision"><option value="">Current promotion</option></select></label>${action("compare-snapshot", "Compare with baseline")}${action("promote-snapshot", "Promote baseline")}</div><p class="sub" id="comparison-announcement" role="status" aria-atomic="true"></p><div class="comparison-output"></div>`;
  select(main, ".source").before(box);
  let previous;
  delete r.comparison;
  const out = select(box, ".comparison-output");
  const announcement = select(box, "#comparison-announcement");
  const notify = (text) => {
    out.replaceChildren();
    announcement.textContent = text;
  };
  const revision = select(box, "#baseline-revision");
  api("projects")
    .then((d) => {
      const history =
        d.projects.find((p) => p.project === r.origin)?.history || [];
      for (const h of history)
        revision.add(new Option(h.time + " · " + h.id, h.id));
    })
    .catch(() => {});
  let comparisonGeneration = 0;
  revision.onchange = () => {
    comparisonGeneration++;
    delete r.comparison;
    notify("Select Compare with baseline to assess this revision.");
  };
  async function compare(currentOnly = false) {
    const generation = ++comparisonGeneration;
    delete r.comparison;
    const { comparison: c } = await api("comparison/compare", {
      project: r.origin,
      report: r.id,
      ...(!currentOnly && revision.value ? { revision: revision.value } : {}),
    });
    if (generation !== comparisonGeneration) return;
    if (currentOnly || !revision.value) previous = c?.prior ?? null;
    if (!c) {
      notify("No baseline saved for this origin.");
      return;
    }
    r.comparison = c;
    const row = (x) =>
      `<article class="change-row"><h3>${esc(x.control)} · ${esc(x.state)}</h3><div class="change-pair"><p><strong>Before</strong>${esc(x.before?.summary || "No prior observation")}</p><p><strong>After</strong>${esc(x.after?.summary || "No current observation")}</p></div></article>`;
    const changes = c.changes.filter(
      (x) => !["unchanged", "persistent"].includes(x.state),
    );
    const stable = c.changes.filter((x) =>
      ["unchanged", "persistent"].includes(x.state),
    );
    const count = (state) => c.changes.filter((row) => row.state === state).length;
    announcement.textContent = c.compatible
      ? `Comparison complete. ${count("improved")} improved, ${count("regressed")} regressed, ${count("unassessed")} unassessed. Full details follow.`
      : `HTTP ${c.afterCapture.context.status}. ${count("incomparable")} controls are incomparable. The earlier findings remain unresolved. Full details follow.`;
    out.innerHTML = `<p>${esc(c.prior)} → ${esc(c.current)} · ${esc(c.compatible ? "Comparable" : c.reasons.join(", "))}</p>${renderComparisonChart(c)}${changes.map(row).join("")}${stable.length ? `<details><summary>${stable.length} persistent or unchanged controls</summary>${stable.map(row).join("")}</details>` : ""}`;
  }
  select(box, "#compare-snapshot").onclick = () =>
    compare().catch((e) => notify(e.message));
  select(box, "#promote-snapshot").onclick = async () => {
    try {
      if (previous === undefined) await compare(true);
      await api("comparison/promote", {
        project: r.origin,
        report: r.id,
        previous,
      });
      previous = r.id;
      comparisonGeneration++;
      delete r.comparison;
      notify("Baseline promoted for 30 days.");
    } catch (e) {
      notify(e.message);
    }
  };
  const search = document.createElement("label");
  search.className = "section";
  search.innerHTML =
    'Search findings <input class="control" type="search" placeholder="Control, evidence ID or observation">';
  select(main, "#ledger").before(search);
  const filter = () => {
    const query = select(search, "input").value.toLowerCase();
    for (const node of main.querySelectorAll(".finding[data-control]")) {
      const state = select(main, ".filter.active")?.dataset.filter || "all";
      node.hidden = !(
        node.textContent.toLowerCase().includes(query) &&
        (state === "all" || state === node.dataset.state)
      );
    }
    const empty = select(main, "#no-findings");
    if (empty)
      empty.hidden = !!main.querySelector(
        ".finding[data-control]:not([hidden])",
      );
  };
  select(search, "input").oninput = filter;
  main
    .querySelectorAll(".filter")
    .forEach((b) => b.addEventListener("click", () => queueMicrotask(filter)));
  for (const c of r.checks) {
    const el = Array.from(main.querySelectorAll(".finding")).find(
      (e) => e.dataset.control === c.id,
    );
    if (!el) continue;
    const panel = document.createElement("div");
    panel.className = "review-path";
    panel.innerHTML = `<h3>Evidence and disposition</h3><p>${esc(c.observationIds.join(", "))} · ${esc(r.captureId)} · route ${esc(r.context.routeKey)} · ${esc(r.context.media)}</p><p>${esc(c.coverage)} · ${esc(c.mapping.asvs || "No direct ASVS mapping")} · ${esc(c.mapping.coverage)} · ${esc(c.audit.judgment)}</p><p>${esc(c.audit.reason)} ${esc(c.audit.challenge)}</p><details><summary>Trace record and guidance</summary><pre>${json({ finding: c.findingId, trace: c.trace, judgment: c.audit, mapping: c.mapping, versions: r.versions, observationDigests: c.observationIds.map((id) => r.evidenceManifest?.observations[id]) })}</pre></details>${c.status === "review" ? `<h3>Proposed remediation</h3><p>${esc(c.proposal.change)}</p><p>${esc(c.proposal.possibleImpact || "")}</p><p>${esc(c.proposal.stack || "")} · ${esc(c.proposal.assumption)} ${esc(c.proposal.verify)}</p><label>Review decision <select class="decision"><option value="open">Open</option><option value="investigate">Investigate</option><option value="approved-for-review">Accept proposal for review</option><option value="deferred">Defer</option></select></label>` : ""}`;
    select(el, ".details").append(panel);
    const decision = select(panel, ".decision");
    if (decision) {
      decision.value = c.disposition;
      decision.onchange = () => {
        c.disposition = decision.value;
        main.dispatchEvent(new Event("report-edited"));
      };
    }
  }
  const btn = document.createElement("button");
  btn.className = "secondary";
  btn.textContent = "Export HTML";
  btn.id = "export-html";
  header.append(btn);
  btn.onclick = () => {
    const chartSheet = Array.from(document.styleSheets).find((sheet) =>
      sheet.href?.endsWith("/assets/charts.css"),
    );
    const css = chartSheet
      ? Array.from(chartSheet.cssRules, (rule) => rule.cssText).join("\n")
      : "";
    const cmp = r.comparison;
    const comparison = cmp
      ? `<h2>Release comparison</h2><p>${esc(cmp.prior)} → ${esc(cmp.current)} · ${esc(cmp.compatible ? "Comparable" : cmp.reasons.join(", "))}</p>${renderComparisonChart(cmp)}`
      : "";
    const html = `<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>AIHPRA assessment</title><style>body{font:16px system-ui,sans-serif;color:#292738;max-width:1050px;margin:2rem auto;padding:0 1rem}section{overflow-wrap:anywhere}h2{margin-top:2rem;color:#262334}p{line-height:1.55}${css}</style><main><h1>Assessment of ${esc(r.origin)}</h1><p>${esc(r.id)} · ${esc(r.time)} · ${esc(r.versions.rules)}</p>${renderAssessmentCharts(r)}${comparison}${r.checks.map((c) => `<section><h2>${esc(c.title)}</h2><p>${esc(c.audit.release === "withhold" ? "Claim withheld · " + c.audit.judgment : c.statement)}</p><p>${esc(c.observation)} · ${esc(c.observationIds.join(", "))}</p><p>${esc(c.audit.judgment)} · ${esc(c.audit.reason)}</p><p>${esc(c.proposal.change)} · ${esc(c.disposition)}</p></section>`).join("")}</main></html>`;
    saveFile(r.id + ".html", html, "text/html");
  };
}

export function mutationLab(main) {
  const section = document.createElement("section");
  section.className = "card section";
  section.innerHTML = `<h2>Controlled mutations and repairs</h2><p class="sub">Change one structured trace and inspect the diagnostics. Imported text has no tool permissions.</p><label>Intervention <select id="mutation"></select></label><details><summary>Use a sanitized trace</summary><label>Structured JSON <textarea id="trace-input" maxlength="16000"></textarea></label></details><div class="actions">${action("mutate", "Run mutation")}</div><div id="mutation-result" role="status"></div>`;
  main.append(section);
  const out = select(section, "#mutation-result"),
    opts = select(section, "select");
  api("interventions")
    .then((data) => {
      opts.innerHTML = data.cases
        .map((c) => `<option value="${esc(c.id)}">${esc(c.label)}</option>`)
        .join("");
      opts.value = "multi";
    })
    .catch((e) => message(out, e));
  select(section, "#mutate").onclick = async () => {
    try {
      const raw = select(section, "textarea").value.trim();
      const r = await api("interventions", {
        case: opts.value,
        ...(raw ? { trace: JSON.parse(raw) } : {}),
      });
      out.innerHTML = `<h3>${esc(r.beforeResult.judgment)} → ${esc(r.afterResult.judgment)}</h3><p>${esc(r.afterResult.reason)}</p><p>Expected: ${esc(r.expected || "unlabeled imported trace")} · After repair: ${esc(r.repairResult.judgment)}</p><p>Changed fields: ${esc(r.changes.join(", "))}. Tool calls: 0.</p><details><summary>Exact inputs and diagnostics</summary><pre>${json(r)}</pre></details>`;
    } catch (e) {
      message(out, e);
    }
  };
}

export function campaignForm(main, storeReport) {
  const section = document.createElement("section");
  section.className = "card section";
  section.innerHTML = `<h2>Authorized multipage assessment</h2><p class="sub">Follow links only to pages you approve. Enter a starting URL and one allowed route per line. Redirect destinations must also be listed.</p><form><label>Starting URL <input type="url" class="control" required name="url" placeholder="https://example.org/"></label><label>Approved routes <textarea name="routes" rows="3" maxlength="5000" placeholder="/docs"></textarea></label><details><summary>Collection limits</summary><div class="study-controls">${Object.entries(
    {
      pages: [1, 6, 3],
      depth: [0, 3, 1],
      requests: [1, 12, 6],
      seconds: [1, 30, 12],
      concurrency: [1, 2, 1],
      redirects: [0, 3, 1],
      bodyBytes: [1024, 262144, 65536],
    },
  )
    .map(
      ([k, [min, max, v]]) =>
        `<label>${k}<input class="control" name="${k}" type="number" min="${min}" max="${max}" value="${v}" required></label>`,
    )
    .join(
      "",
    )}</div></details><label><input type="checkbox" name="authorized" required> I am authorized to assess these read-only routes.</label><div class="actions"><button class="primary">Start assessment</button>${action("cancel-job", "Cancel job")}</div></form><div class="job-status" role="status"></div>`;
  main.append(section);
  const form = select(section, "form"),
    out = select(section, ".job-status"),
    cancel = select(section, "#cancel-job");
  cancel.disabled = true;
  let current = null;
  cancel.onclick = async () => {
    if (current)
      try {
        await api("jobs/" + current, {});
      } catch (e) {
        message(out, e);
      }
  };
  form.onsubmit = async (ev) => {
    ev.preventDefault();
    const button = select(form, ".primary");
    button.disabled = true;
    try {
      const fd = new FormData(form),
        limits = Object.fromEntries(
          [...fd]
            .filter(([k]) => !["url", "routes", "authorized"].includes(k))
            .map(([k, v]) => [k, Number(v)]),
        );
      const job = await api("jobs", {
        url: fd.get("url"),
        routes: fd
          .get("routes")
          .split(/\r?\n/)
          .map((s) => s.trim())
          .filter(Boolean),
        authorized: fd.has("authorized"),
        limits,
      });
      current = job.id;
      cancel.disabled = false;
      while (section.isConnected) {
        const j = await api("jobs/" + current);
        out.textContent =
          j.state + " · " + j.events.map((x) => x.event).join(" → ");
        if (!["running", "queued"].includes(j.state)) {
          if (j.result) {
            const result = j.result;
            out.innerHTML += `<p>${result.visited} visited · ${result.approved} approved · ${result.requests} requests</p>${result.reports.map((r, i) => `<button type="button" class="secondary" data-index="${i}">Open capture ${esc(r.context.routeKey.slice(0, 8))}</button>`).join(" ")}<ul>${(result.routeManifest || result.skipped).map((s) => `<li>${esc(s.routeKey)} · ${esc(s.state || "skipped")} · ${esc(s.reason || s.status || "")}</li>`).join("")}</ul>`;
            out
              .querySelectorAll("[data-index]")
              .forEach(
                (b) =>
                  (b.onclick = () =>
                    storeReport(result.reports[Number(b.dataset.index)])),
              );
          }
          break;
        }
        await new Promise((resolve) => setTimeout(resolve, 350));
      }
    } catch (e) {
      message(out, e);
    } finally {
      current = null;
      button.disabled = false;
      cancel.disabled = true;
    }
  };
}

export function atomicEditor(main) {
  const box = document.createElement("section");
  box.className = "card section";
  box.innerHTML =
    '<h2>Review a compound claim</h2><p class="sub">Check each clause against the original Atlas fixture. Use control names from the evidence ledger and join clauses with AND.</p><label>Controlled claim <textarea maxlength="640">csp is missing on this response AND tls is present on the site</textarea></label><button class="secondary" type="button">Verify atomic claims</button><div role="status"></div>';
  main.append(box);
  select(box, "button").onclick = async () => {
    const out = select(box, "[role=status]");
    try {
      const report = await api("fixture/before");
      const r = await api("atoms", {
        text: select(box, "textarea").value,
        evidence: report.checks.flatMap((c) => c.trace.evidence),
        retrieved: report.checks.map((c) => c.id),
      });
      out.innerHTML = r.atoms
        .map(
          (a) =>
            `<p><strong>${esc(a.text)}</strong><br>${esc(a.result.judgment)} · ${esc(a.result.reason)}</p>`,
        )
        .join("");
    } catch (e) {
      message(out, e);
    }
  };
}
export function inputAdapters(main) {
  configLab(main);
  const box = document.createElement("section");
  box.className = "card section";
  box.innerHTML =
    '<h2>Inspect a selected contract or dependency manifest</h2><p class="sub">Sends the selected JSON to this Studio server for a single in-memory check. Remote references and scripts are never executed. Choose a sanitized document.</p><label>Input format <select><option value="openapi">OpenAPI 3 JSON</option><option value="dependencies">package.json</option></select></label><label>Selected JSON file <input type="file" accept=".json,application/json"></label><button class="secondary" type="button">Inspect selected file</button><pre role="status"></pre>';
  main.append(box);
  select(box, "button").onclick = async () => {
    const out = select(box, "pre");
    try {
      const f = select(box, "input").files[0];
      if (!f || f.size > 65536) throw Error("Choose a JSON file up to 64 KiB.");
      const summary = await api("inspect", {
        kind: select(box, "select").value,
        text: await f.text(),
      });
      out.textContent = JSON.stringify(summary, null, 2);
    } catch (e) {
      message(out, e);
    }
  };
}
export function pilotPanel(main) {
  const box = document.createElement("section");
  box.className = "card section";
  main.firstElementChild.after(box);
  box.innerHTML =
    '<h2>Engineering pilot</h2><p role="status">Loading measured results…</p>';
  capstonePanel(main);
  api("benchmarks/pilot")
    .then((r) => {
      const h = r.allHeaders,
        n = r.language.evaluationAtFrozenThreshold,
        v = r.verification.judgments;
      box.innerHTML = `<h2>Engineering pilot</h2><p>Pilot rules flagged ${h.tp} of ${h.tp + h.fn} external policy failures and ${h.fp} of ${h.fp + h.tn} reference passes. F1 ${h.f1}.</p><p>Structured mutations: ${v.correct}/${v.n} expected judgments. NLI accepted ${n.accepted}/${n.n} held-out family examples with ${n.errors} errors at the pilot threshold.</p><p class="sub">Small author-labeled pilot. External header fixtures are development-visible. Below, archived outputs show the previous implementation.</p><button class="secondary" type="button">Export pilot metrics</button>`;
      select(box, "button").onclick = () =>
        saveFile(
          "assurance-pilot.json",
          JSON.stringify(r, null, 2),
          "application/json",
        );
    })
    .catch((e) => message(select(box, "[role=status]"), e));
}

export function reviewIndex(main, reports, view) {
  const names = {
    findings: [
      "Findings",
      "Search the scoped conclusions in this tab’s reports.",
    ],
    evidence: [
      "Evidence",
      "Trace a measured observation to its capture and claim.",
    ],
    remediation: [
      "Remediation",
      "Review proposed changes and follow their deployment comparisons.",
    ],
  };
  main.innerHTML =
    title(...names[view]) +
    '<section class="card"><label>Search records <input class="control" type="search" placeholder="Control, origin or identifier"></label><div class="record-list"></div></section>';
  const rows = reports.flatMap((r) =>
    r.checks
      .filter((c) => view === "evidence" || c.status === "review")
      .map((c) => ({ r, c })),
  );
  const list = select(main, ".record-list"),
    input = select(main, "input");
  function draw() {
    const q = input.value.trim().toLowerCase();
    const matches = rows.filter(({ r, c }) =>
      [
        r.origin,
        c.title,
        c.observation,
        c.findingId,
        ...(c.observationIds || []),
      ]
        .join(" ")
        .toLowerCase()
        .includes(q),
    );
    list.innerHTML =
      matches
        .map(
          ({ r, c }) =>
            `<article class="change-row"><span class="micro">${esc(r.origin)} · ${esc(c.agent)}</span><h2>${esc(c.title)}</h2><p>${esc(view === "evidence" ? c.observation : view === "remediation" ? c.proposal?.change || c.action : c.statement)}</p><p class="sub">${esc(view === "evidence" ? c.trace.claim.citation : view === "remediation" ? c.disposition || "unreviewed" : c.audit.judgment || c.audit.verdict)}</p><a class="textlink" href="#report/${encodeURIComponent(r.id)}/${encodeURIComponent(c.id)}">Inspect finding and evidence</a></article>`,
        )
        .join("") ||
      '<p>No matching records. <a href="#projects">Assess an Atlas fixture</a> or open the assessment console.</p>';
  }
  input.oninput = draw;
  draw();
}
