import {
  projects,
  reportTools,
  reviewIndex,
  mutationLab,
  campaignForm,
  atomicEditor,
  inputAdapters,
  pilotPanel,
} from "./assurance.mjs";
import {
  bindWorkspace,
  esc,
  $,
  title,
  api,
  agents,
  glyph,
  date,
  icon,
} from "./shared.mjs";
import { sculpture } from "./sculpture.mjs";
import { renderReport } from "./report.mjs";
import { responseCases } from "./response-cases.mjs";
import { vivaPanel } from "./viva.mjs";
import { renderStudy } from "./benchmarks.mjs";
import { renderLab, renderMethod } from "./lab.mjs";

const main = $("#main"),
  side = $("#sidebar"),
  bar = $("#bar");
const navigation = [
  [
    "Workspace",
    [
      ["projects", "Projects and comparisons", "reports"],
      ["console", "Assessment console", "console"],
      ["reports", "Session reports", "reports"],
      ["findings", "Findings", "scan"],
      ["evidence", "Evidence", "book"],
      ["remediation", "Remediation", "code"],
    ],
  ],
  [
    "Verification",
    [
      ["lab", "Verification Lab", "lab"],
      ["agents", "Agent directory", "agents"],
      ["method", "Methodology", "book"],
      ["benchmarks", "Benchmarks", "flask"],
      ["/research/evidence-budget", "Research dashboard", "flask"],
    ],
  ],
];
let account = null,
  reports = [];
function reportsKey() {
  return "aihpra-reports-" + account.workspace;
}
function dropWorkspace() {
  clean();
  clean = () => {};
  if (account) {
    try {
      sessionStorage.removeItem(reportsKey());
    } catch {}
  }
  account = null;
  reports = [];
  bindWorkspace(null);
  document.documentElement.classList.add("session-cover");
  location.replace("/account");
}
async function checkSession(initial = false) {
  try {
    const { user } = await api("auth/session");
    if (!user || (account && user.workspace !== account.workspace)) {
      dropWorkspace();
      return;
    }
    if (initial) {
      account = user;
      bindWorkspace(user.workspace);
      try {
        reports = JSON.parse(sessionStorage.getItem(reportsKey()) || "[]")
          .filter(
            (r) =>
              r &&
              typeof r.id === "string" &&
              Array.isArray(r.checks) &&
              typeof r.origin === "string",
          )
          .slice(0, 12);
      } catch {}
      await route();
    }
    document.documentElement.classList.remove("session-cover");
  } catch (e) {
    document.documentElement.classList.remove("session-cover");
    if (initial || document.body.dataset.rechecking === "true") {
      clean();
      main.innerHTML =
        title("Unable to verify session", e.message) +
        '<button class="secondary" id="retry-session">Reconnect</button>';
      side.replaceChildren();
      bar.replaceChildren();
      $("#retry-session").onclick = () => location.reload();
    }
  }
}
let clean = () => {},
  sequence = 0,
  reference;
const ref = () =>
  reference ||
  (reference = api("reference").catch((e) => {
    reference = null;
    throw e;
  }));
function storeReport(r, participantOrder) {
  reports = [r, ...reports.filter((x) => x.id !== r.id)].slice(0, 12);
  try {
    sessionStorage.setItem(reportsKey(), JSON.stringify(reports));
  } catch {}
  const suffix = ["1", "2"].includes(participantOrder) ? "/participant-" + participantOrder : "";
  location.hash = "report/" + r.id + suffix;
}
function recent(r) {
  return `<a class="recent" href="#report/${esc(r.id)}"><span class="small-icon">${icon("reports")}</span><div><strong>${esc(r.origin.replace(/^https?:\/\//, ""))}</strong><small>${esc(r.mode === "sample" ? "Sample assessment" : "Live assessment")} · ${esc(date(r.time))}</small></div><span class="micro">${r.checks.filter((c) => c.status === "review").length} to review</span>${icon("chev", 15)}</a>`;
}
const sampleRow = `<button class="recent sample-trigger" type="button"><span class="small-icon">${icon("flask")}</span><span><strong>Atlas reference site</strong><small>Sample assessment · reproducible fixture</small></span><span class="micro">Open sample</span>${icon("chev", 15)}</button>`;
import { renderRecentChart } from "./charts.mjs";

function home() {
  main.innerHTML =
    title(
      "Assessment console",
      "Review a deployed website and compare its security controls across releases.",
    ) +
    `<section class="hero"><div class="hero-copy"><a class="textlink" href="/demo">Guided Atlas demo</a><h2>Halluscope</h2><p>Trace a claim to its source. Inspect the citation, scope and counterevidence.</p><a class="hero-action" href="#lab">Explore Halluscope ${icon("up", 14)}</a></div><div class="sculpt"><canvas aria-label="Interactive three-dimensional violet filament knot" role="img"></canvas></div><button class="motion" aria-label="Pause sculpture"></button></section>
  <div class="home-grid"><section class="card"><div class="ic-title"><span class="small-icon">${icon("scan", 18)}</span><h2>New assessment</h2></div><p class="sub">Enter a public domain or the URL of a deployed page.</p><form class="assessment-form"><label for="target">Website URL</label><div class="urlbox">${icon("link", 17)}<input id="target" type="text" inputmode="url" autocomplete="off" spellcheck="false" placeholder="https://example.com" maxlength="2048" required></div><div class="form-actions"><button class="primary" type="submit">${icon("scan", 15)} Run assessment</button><button type="button" class="textlink sample-trigger">Try sample ${icon("arrow", 14)}</button></div><div id="scan-status" aria-live="polite"></div><p class="field-note">${icon("lock", 13)} Public domains · One page per assessment</p></form></section>
  <section class="card"><div class="panel-head"><h2>Agent network</h2><a class="textlink" href="#agents" aria-label="View agent directory">${icon("up", 17)}</a></div><div class="agentrows">${agents.map((a, i) => `<div class="agentrow">${glyph(i)}<strong>${a[0]}</strong><small>${a[3]}</small></div>`).join("")}</div></section></div>
  <section class="section"><div class="row-head"><h2>Recent assessments</h2><a class="textlink" href="#reports">View reports ${icon("arrow", 14)}</a></div><div class="recent-list">${reports.length ? reports.slice(0, 2).map(recent).join("") : sampleRow}</div>${renderRecentChart(reports)}</section>`;
  const form = $("form", main),
    msg = $("#scan-status");
  form.onsubmit = async (e) => {
    e.preventDefault();
    const button = $("button[type=submit]", form);
    button.disabled = true;
    msg.className = "feedback";
    msg.textContent = "Collecting the response and checking its evidence…";
    let url = $("#target").value.trim();
    if (!/^[a-z][a-z\d+.-]*:/i.test(url)) url = "https://" + url;
    try {
      const r = await api("assess", { url });
      if (form.isConnected) storeReport(r);
    } catch (err) {
      msg.className = "error";
      msg.textContent = err.message;
    } finally {
      button.disabled = false;
    }
  };
  clean = sculpture($("canvas", main), $(".motion", main), icon);
}
function attachSamples() {
  main.querySelectorAll(".sample-trigger").forEach((b) => {
    b.onclick = async () => {
      b.disabled = true;
      try {
        const r = await api("sample");
        if (b.isConnected) storeReport(r);
      } catch (err) {
        b.insertAdjacentElement(
          "afterend",
          Object.assign(document.createElement("p"), {
            className: "error",
            textContent: err.message,
          }),
        );
      } finally {
        b.disabled = false;
      }
    };
  });
}
function shell(page) {
  const current = page === "report" ? "reports" : page;
  side.innerHTML =
    `<a class="brand" href="#console"><img src="/assets/mark.svg" alt=""><span class="brand-name">AIHPRA<span class="brand-sub">Security Assurance Studio</span></span></a><button class="side-close" type="button" aria-label="Close navigation">${icon("x", 16)}</button>` +
    navigation
      .map(
        ([group, links]) =>
          `<nav class="navgroup" aria-label="${group}"><p class="navcap">${group}</p>${links.map(([path, name, ic]) => `<a href="${path.startsWith("/") ? path : "#" + path}" class="navlink ${current === path ? "current" : ""}" ${current === path ? 'aria-current="page"' : ""}>${icon(ic, 17)}${name}</a>`).join("")}</nav>`,
      )
      .join("") +
    `<div class="sidefoot"><span class="workspace-mark">${icon("cube", 17)}</span><div><strong class="account-email" title="${esc(account.email)}">${esc(account.email)}</strong><button class="textlink signout" id="signout">Sign out</button><span class="feedback" id="signout-error" role="status"></span></div></div>`;
  $("#signout").onclick = async () => {
    const b = $("#signout");
    b.disabled = true;
    try {
      await api("auth/logout", {});
      try {
        localStorage.setItem("aihpra-auth-change", crypto.randomUUID());
      } catch {}
      dropWorkspace();
    } catch (e) {
      $("#signout-error").textContent = e.message;
      b.disabled = false;
    }
  };
  const closeSide = () => {
    document.body.classList.remove("nav-open");
    $(".mobile-menu")?.setAttribute("aria-expanded", "false");
    $(".mobile-menu")?.focus();
  };
  $(".side-close").onclick = closeSide;
  const name =
    navigation.flatMap((x) => x[1]).find((x) => x[0] === current)?.[1] ||
    "Workspace";
  document.title = `${name} · AIHPRA`;
  bar.innerHTML = `<button class="mobile-menu" type="button" aria-label="Open navigation" aria-controls="sidebar" aria-expanded="false">${icon("menu")}</button><div class="crumb">${icon("folder", 15)} Workspace <span class="slash">/</span> <b>${esc(name)}</b></div><div class="online"><span class="dot"></span><span id="service">Checking studio</span></div>`;
  const service = $("#service");
  api("health")
    .then(() => (service.textContent = "Studio online"))
    .catch(() => (service.textContent = "Studio offline"));
  $(".mobile-menu").onclick = () => {
    const open = document.body.classList.toggle("nav-open");
    $(".mobile-menu").setAttribute("aria-expanded", open);
    if (open) $("a", side).focus();
  };
}
async function route() {
  if (!account) return;
  sequence++;
  const seq = sequence;
  clean();
  clean = () => {};
  document.body.classList.remove("nav-open");
  let [page, id, control] = location.hash.slice(1).split("/");
  page = page || "console";
  shell(page);
  window.scrollTo(0, 0);
  main.focus({ preventScroll: true });
  if (page === "console") {
    home();
    campaignForm(main, storeReport);
    attachSamples();
    return;
  }
  if (page === "participant") {
    const order = id === "2" ? "2" : "1";
    const stages = order === "1" ? ["before", "after", "lost"] : ["before", "lost", "after"];
    main.innerHTML = title("Release review session", "Open the release named by the moderator.") +
      '<section class="card" id="session-releases"><h2>Session releases</h2><div class="actions">' +
      ["A","B","C"].map(label => `<button type="button" class="secondary" data-release="${label}">Assess release ${label}</button>`).join("") +
      '</div><p role="status" class="sub"></p></section>';
    const controls = [...main.querySelectorAll("[data-release]")];
    controls.forEach((button, index) => {
      button.onclick = async () => {
        controls.forEach(b => { b.disabled = true; });
        const notice = main.querySelector("[role=status]");
        try {
          notice.textContent = "Reading the response…";
          const report = await api("fixture/" + stages[index]);
          if (button.isConnected) storeReport(report, order);
        } catch (error) {
          notice.textContent = error.message;
        } finally {
          controls.forEach(b => { b.disabled = false; });
        }
      };
    });
    return;
  }
  if (page === "projects") {
    await projects(main, storeReport);
    return;
  }
  if (["findings", "evidence", "remediation"].includes(page)) {
    reviewIndex(main, reports, page);
    return;
  }
  if (page === "reports") {
    main.innerHTML =
      title(
        "Session reports",
        "Assessments saved in this browser tab for the current session.",
      ) +
      (reports.length
        ? reports.map(recent).join("")
        : `<div class="empty">No saved reports yet. Run a sample below or <a class="textlink" href="/demo">try the guided demo</a>.</div><div class="section">${sampleRow}</div>`);
    attachSamples();
    return;
  }
  if (page === "report") {
    const r = reports.find((x) => x.id === id);
    if (r) {
      const clearReport = renderReport(main, r);
      reportTools(main, r);
      if (control === "participant-1" || control === "participant-2") {
        const link = document.createElement("a");
        link.id = "return-session";
        link.href = "#participant/" + control.slice(-1);
        link.textContent = "Return to session releases";
        main.querySelector(".heading")?.after(link);
      }
      const focused = [...main.querySelectorAll(".finding[data-control]")].find(
        (el) => el.dataset.control === control,
      );
      if (focused) {
        focused.open = true;
        focused.querySelector("summary").focus();
        focused.scrollIntoView({ block: "start" });
      }
      const onEdit = () => {
        try {
          sessionStorage.setItem(reportsKey(), JSON.stringify(reports));
        } catch {}
      };
      main.addEventListener("report-edited", onEdit);
      clean = () => {
        clearReport();
        main.removeEventListener("report-edited", onEdit);
      };
      return;
    }
    main.innerHTML =
      title(
        "Report unavailable",
        "This assessment is no longer in this tab’s session.",
      ) + '<a href="#console" class="secondary">Open console</a>';
    return;
  }
  main.innerHTML = '<p class="sub" role="status">Loading workspace…</p>';
  try {
    if (page === "study" || page === "benchmarks") {
      const snapshot = await api("benchmarks/archive");
      if (seq === sequence) {
        renderStudy(main, snapshot);
        vivaPanel(main);
        responseCases(main);
        pilotPanel(main);
      }
      return;
    }
    const data = await ref();
    if (seq !== sequence) return;
    if (page === "lab") {
      const [rid, cid] = (id || "").split(".");
      const check = reports
        .find((r) => r.id === rid)
        ?.checks.find((c) => c.id === cid);
      renderLab(main, data, check);
      mutationLab(main);
      atomicEditor(main);
      inputAdapters(main);
      return;
    }
    if (page === "agents") {
      main.innerHTML =
        title(
          "Agent directory",
          "Five response assessors share a capture. Additional specialists verify provenance, examine counterevidence and prepare a review.",
        ) +
        `<div class="directory">${agents
          .map(
            (a, i) =>
              `<article class="card">${glyph(i)}<h2>${a[0]}</h2><p class="prose">${a[2]}</p><div class="rule"></div>${data.corpus
                .filter((d) => d.agent === a[0])
                .map(
                  (d) =>
                    `<p class="prose"><a href="${esc(d.source)}" target="_blank" rel="noreferrer">${esc(d.title)} ↗</a></p>`,
                )
                .join("")}</article>`,
          )
          .join(
            "",
          )}<article class="card"><span class="small-icon">${icon("lab")}</span><h2>Halluscope verifier</h2><p class="prose">Replays each claim against its citation, retrieved reference and observation scope.</p><a href="#lab" class="textlink">Open laboratory ${icon("arrow", 15)}</a></article></div>`;
      const contracts = document.createElement("section");
      contracts.className = "card section";
      contracts.innerHTML =
        "<h2>Worker contracts</h2>" +
        data.workers
          .map(
            (w) =>
              `<details><summary>${esc(w.name)}</summary><p>${esc(w.consumes)} → ${esc(w.produces)}</p><p>${esc(w.tools)} · ${esc(w.budget)}</p><p>Failure: ${esc(w.failure)}. Validation: ${esc(w.validation)}.</p></details>`,
          )
          .join("");
      main.append(contracts);
      return;
    }
    if (page === "method") {
      renderMethod(main, data);
      return;
    }
    location.hash = "console";
  } catch (e) {
    if (seq === sequence)
      main.innerHTML =
        title("Workspace unavailable", e.message) +
        '<a class="secondary" href="#console">Return to console</a>';
  }
}
document.addEventListener("keydown", (e) => {
  if (e.key === "Escape" && document.body.classList.contains("nav-open")) {
    document.body.classList.remove("nav-open");
    $(".mobile-menu").setAttribute("aria-expanded", "false");
    $(".mobile-menu").focus();
  }
});
document.addEventListener("click", (e) => {
  if (
    document.body.classList.contains("nav-open") &&
    !side.contains(e.target) &&
    !e.target.closest(".mobile-menu")
  ) {
    document.body.classList.remove("nav-open");
    $(".mobile-menu").setAttribute("aria-expanded", "false");
  }
});
$(".skip").onclick = (e) => {
  e.preventDefault();
  main.focus();
};
side.addEventListener("click", (e) => {
  if (e.target.closest("a")) {
    document.body.classList.remove("nav-open");
    $(".mobile-menu").setAttribute("aria-expanded", "false");
  }
});
document.addEventListener("keydown", (e) => {
  if (e.key !== "Tab" || !document.body.classList.contains("nav-open")) return;
  const nodes = [...side.querySelectorAll("a,button")],
    first = nodes[0],
    last = nodes[nodes.length - 1];
  if (e.shiftKey && document.activeElement === first) {
    e.preventDefault();
    last.focus();
  } else if (!e.shiftKey && document.activeElement === last) {
    e.preventDefault();
    first.focus();
  }
});
window.addEventListener("hashchange", route);
window.addEventListener("workspace-ended", dropWorkspace);
window.addEventListener("storage", (e) => {
  if (e.key === "aihpra-auth-change") checkSession();
});
function cover() {
  document.documentElement.classList.add("session-cover");
  document.body.dataset.rechecking = "true";
}
window.addEventListener("pageshow", (e) => {
  if (e.persisted) checkSession();
});
document.addEventListener("visibilitychange", () => {
  if (!account) return;
  if (document.hidden) {
    cover();
  } else {
    checkSession();
  }
});
window.addEventListener("pagehide", () => {
  cover();
  const input = $("#source-code");
  if (input) {
    input.value = "";
    $("#matches").replaceChildren();
    const file = $("#source-file");
    if (file) file.value = "";
  }
});
checkSession(true);
