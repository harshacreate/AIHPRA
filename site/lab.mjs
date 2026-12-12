import { esc, $, title, api, icon } from "./shared.mjs";

const demos = {
  grounded: "Grounded claim",
  contradiction: "Value contradiction",
  scope_drift: "Scope overreach",
  citation_drift: "Incorrect citation",
  retrieval_gap: "Missing retrieval",
  insufficient_evidence: "Insufficient evidence",
};
function example(mode, source) {
  const t = structuredClone(
    source || {
      claim: {
        control: "hsts",
        value: "present",
        scope: "response",
        citation: "E02",
      },
      evidence: [
        {
          id: "E02",
          control: "hsts",
          value: "present",
          scope: "response",
          summary: "The response declares an HSTS max-age of 31536000.",
        },
      ],
      retrieved: ["hsts", "tls"],
    },
  );
  if (mode === "contradiction")
    t.claim.value = t.evidence[0].value === "present" ? "missing" : "present";
  if (mode === "scope_drift") t.claim.scope = "site";
  if (mode === "citation_drift") t.claim.citation = "unresolved-citation";
  if (mode === "retrieval_gap")
    t.retrieved = t.retrieved.filter((x) => x !== t.claim.control);
  if (mode === "insufficient_evidence") t.evidence[0].value = "unknown";
  return t;
}
function renderLab(main, data, check) {
  main.innerHTML =
    title(
      "Halluscope lab",
      "Trace a hallucination to its evidence, citation, or retrieval context.",
    ) +
    `<div class="tabs" role="group" aria-label="Select experiment"><button id="structured" class="primary" aria-pressed="true">${icon("lab", 15)} Structured replay</button><button id="semantic" class="secondary" aria-pressed="false">${icon("pulse", 15)} Language model replay</button></div><div class="lab-grid"><section class="card" id="lab-input"></section><section class="lab-result" id="verdict" aria-live="polite"></section></div><section class="card section"><div class="panel-head"><h2>Reference evaluation</h2><a class="textlink" href="#method">Methodology ${icon("arrow", 15)}</a></div><p class="sub">${esc(data.evaluation.design)}</p><div class="stats"><div class="stat"><b>${data.evaluation.cases}</b><span>Labeled traces</span></div><div class="stat"><b>${data.evaluation.macroF1.toFixed(2)}</b><span>Structured macro-F1</span></div><div class="stat"><b>${data.evaluation.baselineCorrect}/${data.evaluation.cases}</b><span>Value-only baseline</span></div></div></section>`;
  const input = $("#lab-input"),
    out = $("#verdict");
  let generation = 0;
  function tabs(isSemantic) {
    for (const [id, on] of [
      ["structured", !isSemantic],
      ["semantic", isSemantic],
    ]) {
      const b = $("#" + id);
      b.className = on ? "primary" : "secondary";
      b.setAttribute("aria-pressed", on);
    }
  }
  function structured() {
    generation++;
    tabs(false);
    input.innerHTML = `<h2>Claim trace</h2><p class="sub">${check ? "Loaded from the evidence ledger for " + esc(check.title) + "." : "Compare a structured claim with the observations and references supplied to its generator."}</p><div class="stack section"><div><label for="scenario">Trace scenario</label><select id="scenario">${Object.entries(
      demos,
    )
      .map(
        ([k, v]) =>
          `<option value="${k}">${k === "grounded" && check ? "Original finding" : v}</option>`,
      )
      .join(
        "",
      )}</select></div><div><label for="trace">Editable trace JSON</label><textarea id="trace" rows="13" spellcheck="false"></textarea></div><button id="replay" class="primary">${icon("play", 14)} Replay trace</button><button id="combined-replay" class="secondary">Challenge with structured checks and NLI</button></div>`;
    const run = async () => {
      const seq = ++generation;
      const b = $("#replay");
      b.disabled = true;
      try {
        const trace = JSON.parse($("#trace").value),
          a = await api("audit", trace);
        if (seq !== generation) return;
        out.innerHTML = `<span class="micro">HALLUSCOPE / TRACE ANALYSIS</span><h2>${esc(demos[a.cause] || a.judgment)}</h2><span class="pill ${esc(a.verdict)}">${esc(a.verdict)}</span><p>${esc(a.reason)}</p><p>${esc(a.release)} · Blocked checks: ${esc(a.unevaluable.join(", ") || "none")}</p><div class="rule"></div><h3>Counterargument</h3><p>${esc(a.challenge)}</p><div class="rule"></div><span class="micro">FAILURE SIGNATURE</span><p class="mono">${esc(a.fingerprint)}</p>`;
      } catch (e) {
        if (seq === generation) out.textContent = e.message;
      } finally {
        b.disabled = false;
      }
    };
    const change = () => {
      $("#trace").value = JSON.stringify(
        example($("#scenario").value, check?.trace),
        null,
        2,
      );
      run();
    };
    $("#scenario").onchange = change;
    $("#replay").onclick = run;
    $("#combined-replay").onclick = async (e) => {
      const seq = ++generation,
        b = e.currentTarget;
      b.disabled = true;
      try {
        const r = await api("combined", JSON.parse($("#trace").value));
        if (seq === generation)
          out.innerHTML = `<h2>${esc(r.judgment)}</h2><p>${esc(r.release)} · ${esc(r.structured.reason)}</p><p>${esc(r.scope)}</p><details><summary>Model inputs and decision</summary><pre>${esc(JSON.stringify(r, null, 2))}</pre></details>`;
      } catch (err) {
        if (seq === generation) out.textContent = err.message;
      } finally {
        b.disabled = false;
      }
    };
    change();
  }
  function semantic() {
    generation++;
    tabs(true);
    input.innerHTML = `<h2>Language model replay</h2><p class="sub">Compare one generated claim with the passages returned by a RAG system. DeBERTa runs locally inside the studio container.</p><div class="stack section"><div><label for="claim">Generated claim</label><textarea id="claim" rows="2" maxlength="420">The archive is open on Sundays.</textarea></div><div><label for="passages">Retrieved passages · one per line</label><textarea id="passages" rows="5">The archive is closed every Sunday.\nVisitors can request a reading desk online.</textarea></div><div><label for="citation">Cited passage number</label><input id="citation" class="control" type="number" min="1" max="4" value="1"></div><button class="primary" id="model-run">${icon("play", 14)} Evaluate claim</button></div>`;
    out.innerHTML =
      '<span class="micro">HALLUSCOPE / NATURAL LANGUAGE</span><h2>Evidence comparison</h2><p>Run the claim to inspect the model’s judgment for each passage and the resulting failure signature.</p>';
    $("#model-run").onclick = async () => {
      const b = $("#model-run"),
        seq = ++generation;
      b.disabled = true;
      out.innerHTML =
        "<p>Comparing the claim and passages on the local CPU…</p>";
      try {
        const result = await api("replay", {
          claim: $("#claim").value,
          passages: $("#passages")
            .value.split("\n")
            .map((x) => x.trim())
            .filter(Boolean),
          citation: Number($("#citation").value) - 1,
        });
        if (seq !== generation) return;
        out.innerHTML = `<span class="micro">DEBERTA / NLI REPLAY</span><h2>${esc(result.cause.replaceAll("_", " "))}</h2><span class="pill ${esc(result.verdict)}">${esc(result.verdict)}</span>${result.pairs.map((p) => `<p>Passage ${p.passage} · ${esc(p.label)} · ${(p.score * 100).toFixed(1)}%${p.truncated ? " · input truncated" : ""}</p>`).join("")}<div class="rule"></div><span class="micro">FAILURE SIGNATURE</span><p class="mono">${esc(result.fingerprint)}</p><div class="rule"></div><p>Scores are model outputs. Halluscope abstains on truncated inputs and scores below 70%. Conflicting passages require review.</p>`;
      } catch (e) {
        if (seq === generation) out.textContent = e.message;
      } finally {
        b.disabled = false;
      }
    };
  }
  $("#structured").onclick = structured;
  $("#semantic").onclick = semantic;
  structured();
}
function renderMethod(main, data) {
  main.innerHTML =
    title(
      "Methodology",
      "Assessment scope, evidence interpretation, and reproducible evaluation.",
    ) +
    `<div class="cols"><section class="card prose"><h2>Assessment protocol</h2><p>The collector resolves and pins a public HTTP(S) address for each request, follows up to three redirects and reads up to 256 KiB of the final response. Five deterministic agents share that capture.</p><p>Each of the nine checks reports an observation, its scope, review priority, a control reference and a counterargument. Incomplete evidence can produce an unassessed result.</p><p>Authentication flows, runtime JavaScript, business logic and private application routes fall outside this capture.</p></section>
  <section class="card prose"><h2>Retrieval and adjudication</h2><p>BM25 ranks short reference passages from a versioned control corpus. A template generator pairs the observation with retrieved context. Halluscope preserves a primary cause and reports all observed defects, including mismatched context, conflicting evidence and truncation.</p><p>The language model experiment separately evaluates free-text claim–passage pairs with a quantized DeBERTa natural language inference model. The model’s judgments can be wrong. A fingerprint groups traces with the same failure pattern.</p></section></div>
  <section class="card section"><h2>Structured benchmark</h2><p class="sub">${esc(data.evaluation.design)} A value-only baseline ignores scope, citation and retrieval. Neural replay uses a separate model and is excluded from these scores.</p><table class="numbers"><thead><tr><th>Root cause</th><th>Cases</th><th>Correct</th><th>F1</th></tr></thead><tbody>${data.evaluation.classes.map((c) => `<tr><td>${esc(c.label.replaceAll("_", " "))}</td><td>${c.cases}</td><td>${c.correct}</td><td>${c.f1.toFixed(2)}</td></tr>`).join("")}</tbody></table></section>
  <section class="card section prose"><h2>Language model evaluation</h2><p>On ${data.languageEvaluation.cases} author-labeled English claim–passage pairs, the local model classified ${data.languageEvaluation.correct} correctly. Macro-F1 was ${data.languageEvaluation.macroF1.toFixed(3)}. The two errors labeled neutral evidence as a contradiction. These limited examples illustrate why the model’s score cannot establish a security finding.</p><table class="numbers"><thead><tr><th>Expected / predicted</th><th>Entailment</th><th>Contradiction</th><th>Neutral</th></tr></thead><tbody>${Object.entries(
    data.languageEvaluation.confusion,
  )
    .map(
      ([label, row]) =>
        `<tr><td>${esc(label)}</td><td>${row.entailment}</td><td>${row.contradiction}</td><td>${row.neutral}</td></tr>`,
    )
    .join("")}</tbody></table></section>
  <section class="card section prose"><h2>Sources and attribution</h2><ul class="plain-list"><li><a href="https://cheatsheetseries.owasp.org/cheatsheets/HTTP_Headers_Cheat_Sheet.html">OWASP · HTTP Headers Cheat Sheet ↗</a></li><li><a href="https://developer.mozilla.org/en-US/observatory">Mozilla · HTTP Observatory ↗</a></li><li><a href="https://aclanthology.org/2024.eacl-demo.16/">Es et al. · RAGAs, EACL 2024 ↗</a></li><li><a href="https://huggingface.co/cross-encoder/nli-deberta-v3-xsmall">Sentence Transformers · DeBERTa NLI model ↗</a></li><li><a href="https://github.com/OWASP/CheatSheetSeries">OWASP · Reference repository ↗</a></li></ul><p>AIHPRA’s assessment rules, orchestration, interface, structured verifier and test fixtures are implemented in this project. The neural weights are third-party.</p></section>`;
}

export { renderLab, renderMethod };
