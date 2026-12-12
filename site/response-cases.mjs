import { api, esc } from "./shared.mjs";

export function responseCases(main) {
  const panel = document.createElement("details");
  panel.id = "partial-examiner";
  panel.className = "card section";
  panel.innerHTML = `<summary><strong>Replay a response and inspect the evidence</strong></summary>
    <div class="section"><label>Published fixture <select id="response-cases"><option value="semester-catalog">semester-catalog · mixed</option></select></label>
    <button type="button" class="secondary">Replay</button><p role="status" class="sub"></p><div class="case-results"></div></div>`;
  main.querySelector(".heading").after(panel);
  const select = panel.querySelector("select");
  const status = panel.querySelector("[role=status]");
  const results = panel.querySelector(".case-results");
  let request = 0;
  async function run() {
    const id = select.value;
    const sequence = ++request;
    results.replaceChildren();
    status.textContent = "Replaying the local response…";
    try {
      const data = await api("benchmarks/response-case/" + encodeURIComponent(id));
      if (sequence !== request) return;
      if (select.options.length === 1) {
        select.replaceChildren(...data.choices.map(c => new Option(c.id+" · "+c.control,c.id)));
        select.value = id;
      }
      const {input, actual, reference} = data;
      const match = actual.value === reference.value && actual.judgment === reference.judgment &&
        JSON.stringify([...actual.faults].sort()) === JSON.stringify([...reference.faults].sort());
      const lines = [input.scheme.toUpperCase()+" · HTTP "+input.status, "Content-Type: "+input.media,
        ...input.headers.map(([k,v]) => k+": "+v), "", input.body];
      status.textContent = match ? "Replay complete. All three reference labels matched." : "Replay complete. A reference label differs.";
      results.innerHTML = `<h3>Captured response</h3><p>${input.complete ? "Complete response body" : "Partial response body"} · ${esc(data.control)}</p>
        <pre id="case-input"></pre><div id="case-observation"><h3>What the assessor observed</h3>
        <p>${esc(actual.observation)}</p><p><strong>${esc(actual.judgment)}</strong> · ${esc(actual.value)} · ${esc(actual.coverage)}</p>
        <p>${esc(actual.reason)}</p><p>Faults: ${esc(actual.faults.join(", ") || "none")}</p></div>
        <details><summary>Reference labels and version</summary><p>${esc(reference.value)} · ${esc(reference.judgment)} · ${esc(reference.faults.join(", ") || "no faults")}</p>
        <p>${esc(data.ruleVersion)} · ${esc(data.verifier)} · synthetic response fixture</p></details>`;
      results.querySelector("pre").textContent = lines.join("\n");
    } catch {
      if (sequence === request) status.textContent = "Could not load this response. Select Replay to try again.";
    }
  }
  select.onchange = run;
  panel.querySelector("button").onclick = run;
  panel.ontoggle = () => { if (panel.open && !request) run(); };
}
