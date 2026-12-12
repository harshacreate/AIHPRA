const { test } = require("node:test");
const assert = require("node:assert/strict");
const { webcrypto } = require("node:crypto");
const Module = require("node:module");

test("browser AES-GCM handoff opens an editable buffer at the mapped line", async () => {
  const sample = {
    code: "alpha\nsecond line\nend",
    line: 2,
    language: "plaintext",
    note: "Candidate line",
  };
  const key = await webcrypto.subtle.generateKey(
    { name: "AES-GCM", length: 256 },
    true,
    ["encrypt"],
  );
  const iv = webcrypto.getRandomValues(new Uint8Array(12));
  const bytes = await webcrypto.subtle.encrypt(
    { name: "AES-GCM", iv },
    key,
    new TextEncoder().encode(JSON.stringify(sample)),
  );
  const sealed = Buffer.concat([iv, new Uint8Array(bytes)]).toString("base64");
  const raw = Buffer.from(
    await webcrypto.subtle.exportKey("raw", key),
  ).toString("base64url");
  let handler, opened, selected, diag, error;
  const document = {
    lineCount: 3,
    uri: "untitled:Test",
    lineAt: (line) => ({ range: { start: line, end: line } }),
  };
  const original = {
    ...document,
    uri: "file:original",
    getText: () => sample.code,
  };
  let lastShown;
  const vscode = {
    workspace: {
      getConfiguration: () => ({ get: () => ["http://127.0.0.1:8713"] }),
      onDidCloseTextDocument: () => ({}),
      openTextDocument: async (options) => {
        if (options === "file:original") return original;
        opened = options;
        return document;
      },
    },
    window: {
      registerUriHandler: (h) => {
        handler = h;
        return {};
      },
      showInformationMessage: async () => "Open matching original…",
      showOpenDialog: async () => ["file:original"],
      showTextDocument: async (doc) => (
        (lastShown = doc),
        {
          revealRange: (r) => {
            selected = r.start;
          },
        }
      ),
      showErrorMessage: (s) => {
        error = s;
      },
    },
    languages: {
      createDiagnosticCollection: () => ({
        set: (_, d) => {
          diag = d[0];
        },
      }),
    },
    Selection: class {},
    TextEditorRevealType: { InCenter: 0 },
    Diagnostic: class {
      constructor(r, message) {
        this.message = message;
      }
    },
    DiagnosticSeverity: { Information: 2 },
  };
  const load = Module._load,
    oldFetch = global.fetch;
  try {
    Module._load = function (id, ...args) {
      return id === "vscode" ? vscode : load.call(this, id, ...args);
    };
    require("../editor/extension.cjs").activate({ subscriptions: [] });
    global.fetch = async () => ({ ok: true, json: async () => ({ sealed }) });
    const params = new URLSearchParams({
      origin: "http://127.0.0.1:8713",
      ticket: "t".repeat(43),
      key: raw,
    });
    await handler.handleUri({ path: "/review", query: params.toString() });
    assert.equal(error, undefined);
    assert.equal(opened.content, sample.code);
    assert.equal(selected, 1);
    assert.equal(diag.message, sample.note);
    assert.equal(lastShown.uri, "file:original");
    original.getText = () => "different";
    await handler.handleUri({ path: "/review", query: params.toString() });
    assert.equal(lastShown.uri, "untitled:Test");
    assert.match(error, /differs/);
    params.set("origin", "http://example.org");
    await handler.handleUri({ path: "/review", query: params.toString() });
    assert.match(error, /trustedOrigins/);
  } finally {
    Module._load = load;
    global.fetch = oldFetch;
  }
});
