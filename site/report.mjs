import { esc, $, api, icon, date, saveFile } from "./shared.mjs";
import { chartMarkdown, renderAssessmentCharts } from "./charts.mjs";
import { locate } from "./source.mjs";

const display = {
  review: "Needs review",
  observed: "Observed",
  unassessed: "Unassessed",
};
const pill = (name, label) =>
  `<span class="pill ${esc(name)}">${esc(label || name)}</span>`;
function deploymentLines(r) {
  const d = r.deployment;
  if (!d) return [];
  if (!d.previous)
    return [
      "Baseline recorded. Assess this page again after deployment to compare its controls.",
    ];
  const labels = new Map(r.checks.map((c) => [c.id, c.title]));
  const lines = [
    "Compared with " + d.previous.id + " · " + date(d.previous.time) + ".",
  ];
  for (const [key, label] of [
    ["improved", "Improved"],
    ["regressed", "Regressed"],
    ["unchangedReview", "Still needs review"],
    ["coverageChanged", "Assessment coverage changed"],
  ]) {
    if (d[key].length)
      lines.push(
        label + " · " + d[key].map((id) => labels.get(id) || id).join(", "),
      );
  }
  if (lines.length === 1)
    lines.push("All control states matched the previous capture.");
  return lines;
}
function markdown(r) {
  const lines = [
    `# AIHPRA assessment · ${r.origin}`,
    "",
    `Report ${r.id} | ${r.mode} | ${r.time}`,
    `HTTP ${r.httpStatus} | ${r.redirects} redirect(s) | complete body: ${r.bodyComplete}`,
    r.scope,
    ...deploymentLines(r),
    "",
    chartMarkdown(r),
    "",
  ];
  for (const c of r.checks) {
    lines.push(
      `## ${c.title}`,
      `${display[c.status]}${c.priority ? " · " + c.priority : ""} | ${c.agent}`,
      c.audit.release === "withhold"
        ? "Claim withheld · " + c.audit.judgment
        : "Claim: " + (c.statement || c.observation),
      `Evidence ${c.trace.claim.citation}: ${c.observation}`,
      `Reference context: ${c.context}`,
      `Counterargument: ${c.audit.challenge}`,
      `Halluscope: ${c.audit.verdict} (${c.audit.cause}) · ${c.audit.fingerprint}`,
      c.audit.reason,
      `Review action: ${c.action}`,
      `Disposition: ${c.disposition || "unreviewed"} · Rule: ${r.versions?.rules || r.version}`,
      `Source: ${c.source}`,
      "",
    );
  }
  return lines.join("\n");
}
const b64 = (bytes) => {
  let s = "";
  for (let i = 0; i < bytes.length; i += 8192)
    s += String.fromCharCode(...bytes.subarray(i, i + 8192));
  return btoa(s);
};
async function handoff(payload) {
  if (!crypto.subtle)
    throw Error("Editor encryption requires HTTPS or localhost.");
  const key = await crypto.subtle.generateKey(
      { name: "AES-GCM", length: 256 },
      true,
      ["encrypt"],
    ),
    iv = crypto.getRandomValues(new Uint8Array(12));
  const ciphertext = new Uint8Array(
    await crypto.subtle.encrypt(
      { name: "AES-GCM", iv },
      key,
      new TextEncoder().encode(JSON.stringify(payload)),
    ),
  );
  const sealed = new Uint8Array(iv.length + ciphertext.length);
  sealed.set(iv);
  sealed.set(ciphertext, iv.length);
  const { ticket } = await api("editor", { sealed: b64(sealed) });
  const raw = b64(new Uint8Array(await crypto.subtle.exportKey("raw", key)))
    .replace(/\+/g, "-")
    .replace(/\//g, "_")
    .replace(/=+$/, "");
  return (
    "vscode://aihpra.evidence-review/review?" +
    new URLSearchParams({ origin: location.origin, ticket, key: raw })
  );
}
function sourcePanel(root, r) {
  root.innerHTML = `<div class="panel-head"><div class="ic-title"><span class="small-icon">${icon("code")}</span><h2>Source review</h2></div><span class="private">${icon("lock", 13)} Session only</span></div>
  <p class="sub">Paste code or choose a file to locate configuration and markup associated with a finding. Matches are candidate locations for review.</p>
  <label for="control">Finding to correlate</label><select id="control">${r.checks.map((c) => `<option value="${esc(c.id)}">${esc(c.title)}</option>`).join("")}</select>
  <label for="source-code">Source code</label><textarea id="source-code" rows="6" maxlength="110000" autocomplete="off" spellcheck="false" placeholder="Paste a configuration file, server handler, or HTML document…"></textarea>
  <div class="actions"><label for="source-file" class="secondary">Choose file</label><input id="source-file" class="file-access" type="file" aria-label="Choose a source file"><button class="secondary" id="clear-source">Clear code</button></div><div id="matches" aria-live="polite"></div>
  <p class="field-note">Code stays in this page until you open an encrypted VS Code handoff. <a href="/assets/evidence-review.vsix" download>Editor extension</a></p>`;
  const input = $("#source-code", root),
    select = $("#control", root),
    file = $("#source-file", root),
    matches = $("#matches", root);
  let selectedName = null;
  let language = "plaintext",
    generation = 0;
  function render() {
    generation++;
    matches.replaceChildren();
    if (!input.value) return;
    const control = r.checks.find((c) => c.id === select.value);
    const found = locate(control.id, input.value);
    matches.innerHTML =
      `<p class="sub">${found.length ? `${found.length} candidate line${found.length === 1 ? "" : "s"}${found.length === 80 ? " (display limit)" : ""}.` : "No matching declaration in this snippet. An absent response header may be configured at a reverse proxy or CDN."}</p><div class="candidates">${found.map((m) => `<div class="candidate"><div><small>Line ${m.line} · ${m.reason}</small><code>${esc(m.text)}</code></div><button class="secondary editor-open" data-line="${m.line}">Open in VS Code ${icon("up", 13)}</button></div>`).join("")}</div>` +
      (!found.length
        ? `<button class="textlink editor-open" data-line="1">Review snippet in VS Code ${icon("up", 13)}</button>`
        : "");
    if (selectedName && found.length) {
      const exportButton = document.createElement("button");
      exportButton.className = "secondary";
      exportButton.textContent = "Export candidate locations (SARIF)";
      exportButton.onclick = () => {
        const ruleId = "AIHPRA.source." + control.id;
        const results = found.map((match) => ({
          ruleId,
          level: "note",
          message: {
            text: "Candidate source location for manual review. Runtime causation remains unverified.",
          },
          locations: [
            {
              physicalLocation: {
                artifactLocation: { uri: encodeURIComponent(selectedName) },
                region: { startLine: match.line },
              },
            },
          ],
        }));
        saveFile(
          "source-candidates.sarif",
          JSON.stringify(
            {
              version: "2.1.0",
              runs: [
                {
                  tool: {
                    driver: {
                      name: "AIHPRA source correlation",
                      rules: [{ id: ruleId }],
                    },
                  },
                  results,
                },
              ],
            },
            null,
            2,
          ),
          "application/json",
        );
      };
      matches.append(exportButton);
    }
    matches.querySelectorAll(".editor-open").forEach(
      (b) =>
        (b.onclick = async () => {
          b.disabled = true;
          const token = generation;
          const row = Number(b.dataset.line);
          const note = found.length
            ? `${control.title} · Candidate configuration or markup. ${control.observation} ${control.action}`
            : `${control.title} · No matching declaration. Review the surrounding configuration.`;
          try {
            const url = await handoff({
              code: input.value,
              language,
              line: row,
              note,
            });
            if (token !== generation || !b.isConnected) return;
            const a = document.createElement("a");
            a.href = url;
            a.className = "textlink";
            a.textContent = "Launch VS Code ↗";
            b.parentElement.querySelector("a.textlink")?.remove();
            b.after(a);
            b.disabled = false;
            b.textContent = "Send again";
            a.click();
            setTimeout(() => a.remove(), 60000);
          } catch (e) {
            b.disabled = false;
            b.textContent = e.message;
          }
        }),
    );
  }
  input.oninput = () => {
    selectedName = null;
    render();
  };
  select.onchange = render;
  file.onchange = async () => {
    const f = file.files[0];
    if (!f) return;
    selectedName = null;
    const token = ++generation;
    if (f.size > 110000) {
      matches.textContent = "Choose a text file smaller than 110 KB.";
      file.value = "";
      return;
    }
    try {
      const code = await f.text();
      if (token !== generation || !input.isConnected) return;
      if (code.includes("\0")) throw Error("Choose a plain-text source file.");
      const ext = f.name.split(".").pop().toLowerCase();
      language =
        {
          js: "javascript",
          mjs: "javascript",
          ts: "typescript",
          jsx: "javascriptreact",
          tsx: "typescriptreact",
          py: "python",
          html: "html",
          json: "json",
          css: "css",
          yaml: "yaml",
          yml: "yaml",
          php: "php",
          java: "java",
          go: "go",
        }[ext] || "plaintext";
      selectedName = f.name;
      input.value = code;
      render();
    } catch (e) {
      matches.textContent = e.message;
    }
  };
  $("#clear-source", root).onclick = () => {
    input.value = "";
    file.value = "";
    selectedName = null;
    language = "plaintext";
    render();
    input.focus();
  };
  return {
    selectControl: (id) => {
      select.value = id;
      render();
      root.scrollIntoView({
        behavior: matchMedia("(prefers-reduced-motion: reduce)").matches
          ? "instant"
          : "smooth",
      });
      input.focus({ preventScroll: true });
    },
    clear: () => {
      generation++;
      input.value = "";
      file.value = "";
      matches.replaceChildren();
    },
  };
}
function renderReport(main, r) {
  main.innerHTML = `<div class="heading report-head"><div><div class="meta">${esc(r.mode === "sample" ? "SAMPLE ASSESSMENT" : "LIVE ASSESSMENT")} · ${esc(r.id)}</div><h1>${esc(r.origin.replace(/^https?:\/\//, ""))}</h1><p>Assessment report · ${esc(date(r.time))}</p></div><div class="report-actions"><button class="primary" id="download">${icon("down", 15)} Download report</button><button class="secondary" id="json">Export JSON</button></div></div>
  ${renderAssessmentCharts(r)}
  <p class="sub">${esc(r.scope)}</p><div class="meta"><span>HTTP ${r.httpStatus}</span><span>${r.redirects} redirect(s)</span><span>${r.bodyComplete ? "Complete body" : "Partial body"}</span><span>5 agents</span></div>
  ${
    r.deployment
      ? `<section class="release-note"><h2>Previous capture summary</h2><ul>${deploymentLines(
          r,
        )
          .map((line) => `<li>${esc(line)}</li>`)
          .join("")}</ul></section>`
      : ""
  }<section class="section"><h2>Evidence ledger</h2><div class="filters" role="group" aria-label="Filter findings">${["all", ...Object.keys(display)].map((k, i) => `<button class="filter ${i ? "" : "active"}" aria-pressed="${!i}" data-filter="${k}">${k === "all" ? "All checks" : display[k]}</button>`).join("")}</div>
  <div id="ledger">${[...r.checks]
    .sort(
      (a, b) =>
        ["review", "unassessed", "observed"].indexOf(a.status) -
        ["review", "unassessed", "observed"].indexOf(b.status),
    )
    .map(
      (c) =>
        `<details class="finding" data-state="${esc(c.status)}" data-control="${esc(c.id)}"><summary>${icon("chev", 14)}<span class="micro">${esc(c.trace.claim.citation)}</span><strong>${esc(c.title)}</strong>${pill(c.status, display[c.status])}</summary><div class="details"><div class="meta">${esc(c.agent)}${c.priority ? " · " + esc(c.priority) + " review priority" : ""}</div><p><strong>Claim</strong> · ${esc(c.statement || c.observation)}</p><p><strong>Observation</strong> · ${esc(c.observation)}</p><p><strong>Control context</strong> · ${esc(c.context)}</p><p><strong>Review action</strong> · ${esc(c.action)}</p><p><a href="${esc(c.source)}" target="_blank" rel="noreferrer">Read the control reference ↗</a></p><div class="actions"><button class="secondary audit" aria-expanded="false">${icon("lab", 15)} Hallucination check</button><button class="textlink correlate">${icon("code", 15)} Locate in source</button></div><div class="audit-result" aria-live="polite"></div></div></details>`,
    )
    .join(
      "",
    )}</div><p id="no-findings" class="empty" hidden>No checks match this filter.</p></section><section class="card source"></section>`;
  const source = sourcePanel($(".source", main), r);
  $("#download").onclick = () =>
    saveFile(r.id + ".md", markdown(r), "text/markdown;charset=utf-8");
  $("#json").onclick = () =>
    saveFile(r.id + ".json", JSON.stringify(r, null, 2), "application/json");
  main.querySelectorAll(".filter").forEach(
    (b) =>
      (b.onclick = () => {
        const k = b.dataset.filter;
        main.querySelectorAll(".filter").forEach((x) => {
          x.classList.toggle("active", x === b);
          x.setAttribute("aria-pressed", x === b);
        });
        main
          .querySelectorAll(".finding")
          .forEach((f) => (f.hidden = k !== "all" && f.dataset.state !== k));
        $("#no-findings").hidden =
          k === "all" || r.checks.some((c) => c.status === k);
      }),
  );
  main.querySelectorAll(".finding").forEach((f) => {
    const c = r.checks.find((x) => x.id === f.dataset.control),
      result = $(".audit-result", f),
      b = $(".audit", f);
    $(".correlate", f).onclick = () => source.selectControl(c.id);
    b.onclick = async () => {
      if (b.getAttribute("aria-expanded") === "true") {
        result.replaceChildren();
        b.setAttribute("aria-expanded", "false");
        return;
      }
      b.disabled = true;
      try {
        const verdict = await api("audit", c.trace);
        result.innerHTML = `<div class="auditbox">${pill(verdict.verdict)} <span class="micro">${esc(verdict.fingerprint)}</span><h3>${esc(verdict.cause.replaceAll("_", " "))}</h3><p><strong>Supporting evidence</strong> · ${esc(c.trace.claim.citation)} · ${esc(c.observation)}</p><p><strong>Counterargument</strong> · ${esc(verdict.challenge)}</p><p><strong>Adjudication</strong> · ${esc(verdict.reason)}</p><p><strong>Retrieved controls</strong> · ${c.trace.retrieved.map(esc).join(", ")}</p><div class="actions"><button class="secondary nli">Compare with language model</button></div><p class="nli-output" aria-live="polite"></p><a class="textlink" href="#lab/${esc(r.id)}.${esc(c.id)}">Challenge this trace in the lab ↗</a></div>`;
        b.setAttribute("aria-expanded", "true");
        const compare = $(".nli", result),
          output = $(".nli-output", result);
        compare.onclick = async () => {
          compare.disabled = true;
          output.textContent =
            "Evaluating the wording against the observation…";
          try {
            const n = await api("replay", {
              claim: c.statement || c.observation,
              passages: [c.observation],
              citation: 0,
            });
            output.textContent =
              "Local DeBERTa judgment · " +
              n.verdict +
              " · " +
              n.pairs[0].label +
              " (" +
              (100 * n.pairs[0].score).toFixed(1) +
              "% model score). " +
              n.fingerprint +
              " · Interpret alongside the structured evidence.";
          } catch (e) {
            output.textContent = e.message;
          } finally {
            compare.disabled = false;
          }
        };
      } catch (e) {
        result.textContent = e.message;
      } finally {
        b.disabled = false;
      }
    };
  });
  window.addEventListener("pagehide", source.clear);
  return () => {
    source.clear();
    window.removeEventListener("pagehide", source.clear);
  };
}

export { renderReport };
