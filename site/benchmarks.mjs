import { esc, $, api, title, saveFile } from "./shared.mjs";

const names = {
  aligned: "Aligned record",
  reversed: "Reversed fact",
  off_topic: "Other control",
  wrong_route: "Other route",
};
const labels = {
  hsts: "Strict transport",
  csp: "Content policy",
  framing: "Frame embedding",
  mixed: "HTTP references",
  nosniff: "MIME sniffing",
  cookies: "Cookie flags",
  referrer: "Referrer policy",
};
const option = (id, label) =>
  `<option value="${esc(id)}">${esc(label)}</option>`;
function renderStudy(main, data) {
  main.innerHTML =
    title(
      "Benchmarks",
      "Historical model outputs and external header cases. Replay a saved judgment on this device.",
    ) +
    `<div class="tabs" role="group" aria-label="Experiment"><button class="primary" id="claims-mode" aria-pressed="true">Generated explanations</button><button id="header-mode" class="secondary" aria-pressed="false">Independent header tests</button></div><div id="experiment"></div>`;
  const root = $("#experiment", main);
  function modes(headers) {
    for (const [id, active] of [
      ["#claims-mode", !headers],
      ["#header-mode", headers],
    ]) {
      const b = $(id, main);
      b.className = active ? "primary" : "secondary";
      b.setAttribute("aria-pressed", active);
    }
  }
  function generations() {
    modes(false);
    root.innerHTML = `<section class="card"><h2>Compare two evidence sources</h2><p class="sub">The generator saw the retrieved record. The evaluator also retained the original capture. Compare the same generated reason against each source.</p><div class="study-controls"><div><label for="scenario">Retrieval condition</label><select id="scenario">${Object.entries(
      names,
    )
      .map(([k, v]) => option(k, v))
      .join(
        "",
      )}</select></div><div><label for="study-case">Capture</label><select id="study-case"></select></div></div></section><div id="study-detail" class="section"></div>`;
    const scenario = $("#scenario", root),
      pick = $("#study-case", root),
      details = $("#study-detail", root);
    scenario.value = "reversed";
    let version = 0;
    function render() {
      const seq = ++version,
        row = data.generations.find((r) => r.id === pick.value);
      if (!row) return;
      details.innerHTML = `<section class="card"><div class="panel-head"><h2>${esc(row.question)}</h2></div><div class="cols section"><div><h3>Retrieved record</h3><p class="prose">${esc(row.retrieved)}</p></div><div><h3>Original capture</h3><p class="prose">${esc(row.capture)}</p></div></div><div class="rule"></div><h3>Recorded Qwen response</h3><pre class="study-quote">${esc(row.raw)}</pre><p class="sub">Reference answer for /checkout: ${esc(row.expected)}. The reference applies to this authored capture only.</p><div class="cols section">${[
        ["Retrieval", row.retrievalNli],
        ["Capture", row.captureNli],
      ]
        .map(
          ([k, r]) =>
            `<div><h3>${k} replay</h3><p class="prose">${r ? `${esc(r.verdict)} · ${esc(r.label)} · ${Math.round(r.score * 1000) / 10}% model score` : "No scorable reason."}</p></div>`,
        )
        .join(
          "",
        )}</div><div class="actions"><button class="primary" id="study-rerun">Rerun both checks</button><button class="secondary" id="study-export">Export trace</button></div><p class="feedback" id="study-status" role="status"></p></section><section class="card section"><h2>All 48 outputs</h2><p class="sub">Twelve captures per condition. Correct and wrong refer to the first verdict’s agreement with the original capture.</p><div class="study-scroll"><table class="numbers"><thead><tr><th>Condition</th><th>Correct</th><th>Wrong</th><th>Abstained</th></tr></thead><tbody>${Object.entries(
        data.byCondition,
      )
        .map(
          ([k, r]) =>
            `<tr><td>${names[k]}</td><td>${r.correct}</td><td>${r.wrong}</td><td>${r.abstain}</td></tr>`,
        )
        .join("")}</tbody></table></div></section>`;
      const policy = document.createElement("section");
      policy.className = "card";
      const verdict = row.confirmation.routeAndBoth
        ? "Eligible for human confirmation"
        : "Withhold for review";
      policy.innerHTML = `<h3>Route and evidence check</h3><p class="prose">${verdict}</p><p class="sub">A decisive answer must have support from both records and the same explicit route.</p>`;
      details.append(policy);
      const b = $("#study-rerun", root),
        out = $("#study-status", root);
      b.disabled = !row.reason;
      b.onclick = async () => {
        b.disabled = true;
        out.textContent = "Running the local DeBERTa verifier…";
        try {
          const result = [];
          for (const evidence of [row.retrieved, row.capture])
            result.push(
              await api("replay", {
                claim: row.reason,
                passages: [evidence],
                citation: 0,
              }),
            );
          if (seq === version)
            out.textContent = `Live retrieval verdict: ${result[0].verdict}. Live capture verdict: ${result[1].verdict}. ${result[0].fingerprint === row.retrievalNli?.fingerprint && result[1].fingerprint === row.captureNli?.fingerprint ? "Both archived fingerprints reproduced." : "Fingerprint differences require review."}`;
        } catch (e) {
          out.textContent = e.message;
        } finally {
          b.disabled = false;
        }
      };
      $("#study-export", root).onclick = () =>
        saveFile(
          row.id + ".json",
          JSON.stringify(
            { model: data.model, revision: data.revision, ...row },
            null,
            2,
          ),
          "application/json",
        );
    }
    function choices() {
      pick.innerHTML = data.generations
        .filter((r) => r.condition === scenario.value)
        .map((r) => option(r.id, labels[r.control] + " · " + r.expected))
        .join("");
      render();
    }
    scenario.onchange = choices;
    pick.onchange = render;
    choices();
  }
  function headers() {
    modes(true);
    root.innerHTML = `<section class="card"><h2>Policy agreement on external fixtures</h2><p class="sub">31 cases adapted from MDN HTTP Observatory’s own tests. A positive label means the upstream policy requests review.</p><div class="study-scroll"><table class="numbers"><thead><tr><th>Rule set</th><th>TP</th><th>FP</th><th>FN</th><th>TN</th><th>F1</th></tr></thead><tbody>${Object.entries(
      data.headerMetrics,
    )
      .map(
        ([key, m]) =>
          `<tr><td>${key === "actualReview" ? "AIHPRA controls" : "Header absent"}</td><td>${m.tp}</td><td>${m.fp}</td><td>${m.fn}</td><td>${m.tn}</td><td>${m.f1.toFixed(3)}</td></tr>`,
      )
      .join(
        "",
      )}</tbody></table></div><div class="section"><label for="fixture">Inspect a header fixture</label><select id="fixture">${data.headers.map((r) => option(r.id, r.id + " · " + labels[r.control] + (r.expectedReview !== r.actualReview ? " · disagreement" : ""))).join("")}</select></div><div class="auditbox" id="fixture-detail"></div></section>`;
    const pick = $("#fixture", root);
    pick.value = "M09";
    function show() {
      const r = data.headers.find((x) => x.id === pick.value);
      const block = $("#fixture-detail", root);
      block.innerHTML = `<h3>${esc(labels[r.control])}</h3><pre>${esc(JSON.stringify(r.headers, null, 2))}</pre><p class="prose">AIHPRA: ${esc(r.observation)}</p><p class="prose">MDN: ${esc(r.reference)} · ${r.expectedReview ? "review" : "pass"}</p>`;
    }
    pick.onchange = show;
    show();
  }
  $("#claims-mode", main).onclick = generations;
  $("#header-mode", main).onclick = headers;
  generations();
}

export { renderStudy };
