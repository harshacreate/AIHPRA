import { api, esc, $, icon } from "./shared.mjs";
import { sculpture } from "./sculpture.mjs";

const area = $("#account-view");
let preview = null,
  ready = false,
  minimumPasswordLength = 15,
  mode,
  token = null,
  pending;
try {
  pending = JSON.parse(sessionStorage.getItem("aihpra-pending") || "null");
} catch {}
function readLink() {
  const initial = location.hash.slice(1).split("/");
  if (["create", "reset"].includes(initial[0]) && initial[1]) {
    mode = initial[0] === "create" ? "activate" : "change";
    token = initial[1];
    history.replaceState(null, "", "/account#finish");
  }
}
readLink();
function remember(value) {
  pending = value;
  try {
    if (value) sessionStorage.setItem("aihpra-pending", JSON.stringify(value));
    else sessionStorage.removeItem("aihpra-pending");
  } catch {}
}
function notice(text, bad = false) {
  const n = $("#account-status");
  if (n) {
    n.className = "status-line " + (bad ? "error" : "feedback");
    n.textContent = text;
  }
}
function enter() {
  remember(null);
  try {
    localStorage.setItem("aihpra-auth-change", crypto.randomUUID());
  } catch {}
  location.replace("/");
}
function href(view, label) {
  return `<a class="textlink" href="#${view}">${esc(label)}</a>`;
}
const emailInput = `<label for="email">Email address</label><input class="control" id="email" name="email" type="email" autocomplete="email" maxlength="254" placeholder="you@gmail.com" required>`;
function heading(name, sub) {
  return `<h1 id="access-title">${name}</h1><p>${sub}</p>`;
}
async function requestMail(email, purpose) {
  await api("auth/start", { email, purpose });
  remember({ email, purpose });
  if (location.hash !== "#sent") location.hash = "sent";
  else {
    render();
    notice("Email request accepted. Check the newest message.");
  }
}
function bindForm(fn) {
  const form = $("form", area);
  form.onsubmit = async (e) => {
    e.preventDefault();
    const button = $("button[type=submit]", form);
    button.disabled = true;
    notice("Working…");
    try {
      await fn(form);
    } catch (err) {
      notice(err.message, true);
    } finally {
      button.disabled = false;
    }
  };
}
function render() {
  if (!ready) return;
  readLink();
  const fragment = location.hash.slice(1);
  if (fragment !== "finish") token = null;
  const fallback = fragment === "finish" ? "signup" : "login";
  const phase =
    fragment === "finish" && token
      ? mode
      : ["login", "signup", "forgot", "sent"].includes(fragment)
        ? fragment
        : fallback;
  const tabs = `<nav class="switches" aria-label="Account access"><a href="#login" ${phase === "login" ? 'aria-current="page"' : ""}>Sign in</a><a href="#signup" ${phase === "signup" ? 'aria-current="page"' : ""}>Create account</a></nav>`;
  const message =
    '<p id="account-status" class="status-line" role="status"></p>';
  const previewNote = preview
    ? '<p class="access-note">Development mode delivers account emails to the local inbox on this Mac.</p>'
    : "";
  if (phase === "sent" && pending) {
    const { email, purpose } = pending;
    area.innerHTML = `<div class="step-icon">${icon("shield")}</div>${heading("Check your inbox", `We accepted the request for <span class="mail-address">${esc(email)}</span>. Follow the instructions in the email to continue.`)}
    ${preview ? `<a id="preview-inbox" class="primary" href="${esc(preview)}" target="_blank" rel="noreferrer">Open local inbox ${icon("up", 14)}</a>${previewNote}` : ""}
    <div class="compact-actions"><button class="textlink" id="resend">Resend email</button>${href(purpose === "reset" ? "forgot" : "signup", "Change email address")}</div>${message}<p class="foot-action">${href("login", "Return to sign in")}</p>`;
    const resend = $("#resend");
    resend.onclick = async () => {
      resend.disabled = true;
      notice("Requesting another email…");
      try {
        await requestMail(email, purpose);
      } catch (e) {
        notice(e.message, true);
      } finally {
        resend.disabled = false;
      }
    };
  } else if (phase === "activate" || phase === "change") {
    const create = phase === "activate";
    area.innerHTML = `<div class="step-icon">${icon("lock")}</div>${heading(create ? "Choose your password" : "Reset your password", create ? "Set a password for your verified email address to open the assessment console." : "Choose a new password to restore access to your account.")}
      <form><label for="password">New AIHPRA password</label><input class="control" type="password" id="password" name="new-password" autocomplete="new-password" minlength="${minimumPasswordLength}" maxlength="128" required><p class="feedback">Use ${minimumPasswordLength} to 128 characters. A passphrase works well.</p><label for="confirm">Confirm password</label><input class="control" type="password" id="confirm" autocomplete="new-password" required><button class="primary" type="submit">${create ? "Create account" : "Save new password"} ${icon("arrow", 15)}</button></form>${message}<p class="foot-action">${href(create ? "signup" : "forgot", "Request a new link")}</p>`;
    bindForm(async () => {
      const password = $("#password").value;
      if (password !== $("#confirm").value)
        throw Error("The passwords must match.");
      await api("auth/finish", {
        token,
        password,
        purpose: create ? "create" : "reset",
      });
      enter();
    });
  } else if (phase === "signup" || phase === "forgot") {
    const signup = phase === "signup";
    area.innerHTML = `${signup ? tabs : ""}${heading(signup ? "Create an account" : "Reset your password", signup ? "Verify your email address to start reviewing your deployed website." : "Enter your account email to request a password reset link.")}
    <form>${emailInput}<button class="primary" type="submit">${signup ? "Send verification email" : "Send reset email"} ${icon("arrow", 15)}</button></form>${message}${previewNote}${signup ? "" : `<p class="foot-action">${href("login", "Return to sign in")}</p>`}`;
    if (pending?.email) $("#email").value = pending.email;
    bindForm(async () =>
      requestMail($("#email").value.trim(), signup ? "create" : "reset"),
    );
    if (fragment === "finish")
      notice("Reopen the email link or request a new one.", true);
  } else {
    area.innerHTML = `${tabs}${heading("Sign in to AIHPRA", "Open your developer workspace to assess a public domain and track changes between deployments.")}
    <form>${emailInput}<div class="pass-label"><label for="password">AIHPRA password</label>${href("forgot", "Forgot password?")}</div><input class="control" id="password" name="password" type="password" autocomplete="current-password" maxlength="128" required><button type="submit" class="primary">Sign in ${icon("arrow", 15)}</button></form>${message}<p><a class="textlink" href="/demo">Try the Atlas demo without signing in</a></p>`;
    bindForm(async () => {
      await api("auth/login", {
        email: $("#email").value,
        password: $("#password").value,
      });
      enter();
    });
  }
  document.title = ($("#access-title")?.textContent || "Account") + " · AIHPRA";
}
async function load() {
  try {
    const state = await api("auth/session");
    if (state.user && !token) {
      location.replace("/");
      return;
    }
    preview = state.previewInbox;
    minimumPasswordLength = state.minimumPasswordLength;
    $("#access-mode").textContent = preview
      ? "Local development"
      : "Developer workspace";
    ready = true;
    render();
  } catch (e) {
    area.innerHTML =
      heading("Unable to connect", esc(e.message)) +
      '<button id="retry" class="secondary">Retry connection</button>';
    $("#retry").onclick = load;
  }
}
window.addEventListener("hashchange", render);
window.addEventListener("storage", (e) => {
  if (e.key === "aihpra-auth-change" && !token) load();
});
window.addEventListener("pageshow", (e) => {
  if (e.persisted) load();
});
document.addEventListener("visibilitychange", () => {
  if (!document.hidden && pending && location.hash === "#sent") load();
});
sculpture($("canvas"), $(".motion"), icon);
load();
