import { api, esc } from "./shared.mjs";

export function vivaPanel(main) {
  const panel = document.createElement("details");
  panel.className = "card section";
  panel.id = "viva-case";
  panel.innerHTML = '<summary><strong>Viva case 240 · a cookie claim with the wrong citation</strong></summary><div class="section"></div>';
  main.querySelector(".heading").after(panel);
  let loaded = false;
  const body = panel.lastElementChild;
  panel.ontoggle = async () => {
    if (!panel.open || loaded) return;
    loaded = true;
    body.textContent = "Loading recorded case…";
    try {
      const data = await api("benchmarks/distinction");
      const rows = [["Docker",data.docker],["Native macOS",data.macos]];
      body.innerHTML = `<h2>What did the evidence support?</h2><p><strong>Claim</strong> · ${esc(data.docker.input.claim)}</p><p><strong>Cited observation</strong> · ${esc(data.docker.input.passages[0])}</p>
        <p>The cited observation describes mixed content. Halluscope records citation drift for the cookie claim.</p>
        <table><caption>Recorded neural decisions at the ${esc(data.docker.threshold)} cutoff</caption><thead><tr><th scope="col">Runtime</th><th scope="col">Contradiction score</th><th scope="col">Neural judgment</th><th scope="col">Combined release</th></tr></thead>
        <tbody>${rows.map(([name,record]) => `<tr><th scope="row">${name}</th><td>${esc(record.pair.score)}</td><td>${esc(record.neural)}</td><td>${record.combinedReleased ? "Released" : "Withheld"}</td></tr>`).join("")}</tbody></table>
        <p>On the eight reserved synthetic family cases, exact fault sets matched in ${esc(data.methods.structured.exactFaults)}/${esc(data.methods.structured.cases)} cases for the published distinction verifier and ${esc(data.methods["starting-release"].exactFaults)}/${esc(data.methods["starting-release"].cases)} for the frozen verifier.</p>`;
    } catch {
      loaded = false;
      body.textContent = "The case record could not be loaded. Close and reopen it to retry.";
    }
  };
}
