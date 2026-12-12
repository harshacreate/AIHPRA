import { icon } from "./icons.mjs";

const esc = (v) =>
  String(v ?? "").replace(
    /[&<>"']/g,
    (c) =>
      ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[
        c
      ],
  );
const $ = (s, base = document) => base.querySelector(s);
const title = (name, subtitle) =>
  `<div class="heading"><div><h1>${esc(name)}</h1><p>${esc(subtitle)}</p></div></div>`;
let activeWorkspace = null;
export function bindWorkspace(id) {
  activeWorkspace = id;
}
async function api(path, body) {
  const headers = {};
  const protectedCall = !path.startsWith("auth/") && path !== "health";
  if (activeWorkspace && protectedCall)
    headers["X-AIHPRA-Workspace"] = activeWorkspace;
  if (body !== undefined) headers["Content-Type"] = "application/json";
  const r = await fetch("/api/" + path, {
    method: body === undefined ? "GET" : "POST",
    headers,
    cache: "no-store",
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  if (r.status === 401 && protectedCall) {
    window.dispatchEvent(new Event("workspace-ended"));
  }
  const data = await r
    .json()
    .catch(() => ({ error: "The studio returned an unreadable response." }));
  if (!r.ok) throw Error(data.error || "The request could not be completed.");
  return data;
}
const agents = [
  [
    "Transport",
    "globe",
    "HTTPS delivery and strict transport policy.",
    "2 controls",
  ],
  [
    "Browser policy",
    "shield",
    "Content Security Policy and framing declarations.",
    "2 controls",
  ],
  [
    "Response hygiene",
    "headers",
    "MIME sniffing and referrer declarations.",
    "2 controls",
  ],
  [
    "Cookie posture",
    "cookie",
    "Secure attributes on cookies issued by the response.",
    "1 control",
  ],
  [
    "Resource integrity",
    "cube",
    "HTTP references and integrity attributes on external scripts.",
    "2 controls",
  ],
];
const glyph = (i) =>
  `<span class="agentglyph tone${i}">${icon(agents[i][1], 16)}</span>`;
const date = (t) =>
  new Date(t).toLocaleString(undefined, {
    month: "short",
    day: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
function saveFile(name, content, type) {
  const url = URL.createObjectURL(new Blob([content], { type })),
    a = document.createElement("a");
  a.href = url;
  a.download = name;
  document.body.append(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1500);
}

export { esc, $, title, api, agents, glyph, date, saveFile, icon };
