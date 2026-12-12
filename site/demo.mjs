const pages = [
  ["A policy is missing", "The account page loads. Its response has no enforcing CSP header.",
    "A supported claim can describe a problem. Release means the statement has evidence."],
  ["A header appears", "The same page now returns an enforcing header. The two responses are comparable.",
    "Presence improved. The policy still needs review for strength and coverage on other pages."],
  ["The page is unavailable", "The server returns a different kind of response. The original page can no longer be assessed.",
    "A missing finding does not prove a fix. Restore the page and collect comparable evidence."],
];
const get = id => document.getElementById(id);
const write = (id, text) => { get(id).textContent = text; };

async function start() {
  try {
    const response = await fetch("/api/atlas-demo", {signal: AbortSignal.timeout(10000)});
    if (!response.ok) throw new Error();
    const data = await response.json();
    if (!Array.isArray(data) || data.length !== pages.length) throw new Error();
    let current = 0;
    function show(index) {
      current = index;
      const row = data[index];
      const [stage, meaning, lesson] = pages[index];
      document.querySelectorAll("#review li").forEach((item, i) =>
        item.setAttribute("aria-current", i === index ? "step" : "false"));
      write("count", `Step ${index + 1} of ${pages.length}`);
      write("stage", stage);
      write("meaning", meaning);
      write("lesson", lesson);
      write("status", `HTTP ${row.status}`);
      write("observation", row.observation);
      write("judgment", row.judgment.replaceAll("-", " "));
      write("decision", row.decision === "release" ? "Release the claim" : "Withhold the claim");
      write("change", row.change || "Starting point");
      get("back").disabled = index === 0;
      write("next", index === pages.length - 1 ? "Start again" : "Next step");
      get("stage").focus();
    }
    get("back").onclick = () => show(Math.max(0, current - 1));
    get("next").onclick = () => show((current + 1) % pages.length);
    get("review").hidden = false;
    show(0);
    get("notice").hidden = true;
  } catch {
    get("review").hidden = true;
    write("notice", "Examples could not load. Check that the local studio is running, then retry.");
    get("retry").hidden = false;
  }
}
start();
