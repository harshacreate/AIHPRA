import { renderBenchmarkCharts } from "./charts.mjs";
import { api, esc, saveFile } from "./shared.mjs";

export function configLab(main) {
  const panel = document.createElement("section");
  panel.className = "card section";
  panel.innerHTML = `<h2>Static hosting review</h2><p class="sub">Choose a sanitized netlify.toml and the static route it serves. The file is parsed in memory and discarded after the request.</p><div class="stack"><label>Selected netlify.toml <input id="static-file" type="file" accept=".toml"></label><label>Static route <input class="control" id="static-route" value="/" maxlength="256"></label><button class="secondary" id="review-config">Inspect declaration</button></div><div role="status" id="static-status"></div><div class="rule"></div><h3>Confirm a correction on the local fixture</h3><p>Review the exact change to the sample configuration, then apply it in an isolated, disposable HTTP service. Three approved routes are reassessed.</p><button class="secondary" id="preview-config">Review fixture diff</button><div id="config-preview" aria-live="polite"></div><div id="config-result" role="status"></div>`;
  main.append(panel);
  const el = (s) => panel.querySelector(s);
  el("#review-config").onclick = async () => {
    const out = el("#static-status");
    try {
      const f = el("#static-file").files[0];
      if (!f || f.name !== "netlify.toml" || f.size > 65536)
        throw Error("Choose netlify.toml up to 64 KiB.");
      const r = await api("inspect", {
        kind: "netlify",
        text: await f.text(),
        route: el("#static-route").value,
      });
      out.innerHTML = `<p><strong>${esc(r.state)}</strong> · ${esc(r.reason)}</p><p>${esc(r.locator ? r.locator.file + " line " + r.locator.line + " · " + r.locator.kind : "A reliable source line is unavailable.")}</p><details><summary>Parsed control declarations</summary><pre>${esc(JSON.stringify(r.declarations || [], null, 2))}</pre></details>`;
    } catch (e) {
      out.textContent = e.message;
    }
  };
  el("#preview-config").onclick = async () => {
    const box = el("#config-preview"),
      out = el("#config-result");
    out.textContent = "";
    try {
      const p = await api("config-trial");
      box.innerHTML = `<pre>${esc(p.diff)}</pre><button class="primary" id="apply-config">Apply reviewed fixture change and reassess</button>`;
      el("#apply-config").onclick = async (e) => {
        const b = e.currentTarget;
        b.disabled = true;
        out.textContent = "Running two HTTP campaigns…";
        try {
          const r = await api("config-trial", {
            reviewed: true,
            digest: p.digest,
          });
          out.innerHTML = `<p>${r.requests[0]} requests before · ${r.requests[1]} after</p>${r.routes.map((x) => `<details class="finding"><summary>${esc(x.route)} · ${esc(x.change)}</summary><div class="details"><p>HTTP ${esc(x.status)} · ${esc(x.reasons?.join(", ") || "comparable capture conditions")}</p><p><strong>Before</strong> ${esc(x.beforeEvidence?.summary ?? "Unavailable")}</p><p><strong>After</strong> ${esc(x.afterEvidence?.summary ?? "Unavailable")}</p><p class="mono">${esc(x.beforeEvidence?.id ?? "")} → ${esc(x.afterEvidence?.id ?? "")}</p></div></details>`).join("")}`;
          const route = r.routes.find(
            (x) => x.route === "/" && x.beforeEvidence?.trace,
          );
          if (route) {
            const challenge = document.createElement("div");
            challenge.innerHTML =
              '<h3>Challenge the original / observation</h3><div class="actions"><button class="secondary" id="trial-citation">Change the citation</button><button class="secondary" id="trial-conflict">Add conflicting evidence</button></div><p id="trial-challenge" role="status"></p>';
            out.append(challenge);
            for (const name of ["citation", "conflict"]) {
              challenge.querySelector("#trial-" + name).onclick = async () => {
                const status = challenge.querySelector("[role=status]");
                const controls = challenge.querySelectorAll("button");
                controls.forEach((button) => (button.disabled = true));
                try {
                  const result = await api("interventions", {
                    case: name,
                    trace: route.beforeEvidence.trace,
                  });
                  status.textContent = [
                    route.beforeEvidence.id,
                    result.beforeResult.judgment +
                      " → " +
                      result.afterResult.judgment,
                    result.afterResult.failures.join(", "),
                    result.afterResult.reason,
                    "After repair: " + result.repairResult.judgment,
                  ].join(" · ");
                } catch (error) {
                  status.textContent = error.message;
                } finally {
                  controls.forEach((button) => (button.disabled = false));
                }
              };
            }
          }
        } catch (err) {
          out.textContent = err.message;
        } finally {
          b.disabled = false;
        }
      };
    } catch (e) {
      box.textContent = e.message;
    }
  };
}

export function capstonePanel(main) {
  const box = document.createElement("section");
  box.className = "card section";
  box.innerHTML =
    '<h2>Capstone evaluation</h2><div role="status">Loading frozen results…</div>';
  main.firstElementChild.after(box);
  const out = box.querySelector("[role=status]");
  api("benchmarks/capstone")
    .then((r) => {
      const a = r.attribution,
        g = r.release.structured,
        u = r.release.ungated;
      out.innerHTML = `<p>${r.responses.correct}/${r.responses.n} response labels matched. Exact fault attribution rose from ${a.oldExact} to ${a.exact} of ${a.n} controlled traces.</p><p>Ungated errors: ${u.badReleased}/${u.released}. Gated errors: ${g.badReleased}/${g.released}. Useful candidates retained: ${g.goodReleased}/${g.supportedEligible}.</p><p class="sub">Single-author synthetic fixtures. The strict released-error reduction target was ${r.release.targetMet ? "met" : "unmet"}.</p>${renderBenchmarkCharts(r)}<details><summary>Verification methods</summary><table class="numbers"><thead><tr><th>Method</th><th>Correct / total</th><th>Macro-F1</th></tr></thead><tbody>${Object.entries(
        r.claims,
      )
        .map(
          ([name, v]) =>
            `<tr><td>${esc(name)}</td><td>${v.correct}/${v.n}</td><td>${v.macroF1.toFixed(3)}</td></tr>`,
        )
        .join(
          "",
        )}</tbody></table></details><button type="button" class="secondary">Export capstone metrics</button>`;
      out.querySelector("button").onclick = () =>
        saveFile(
          "capstone-results.json",
          JSON.stringify(r, null, 2),
          "application/json",
        );
    })
    .catch((e) => (out.textContent = e.message));
}
