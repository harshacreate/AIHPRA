const vscode = require("vscode");
const { createDecipheriv } = require("node:crypto");
function activate(context) {
  const diagnostics = vscode.languages.createDiagnosticCollection("AIHPRA");
  async function reveal(doc, payload) {
    const editor = await vscode.window.showTextDocument(doc);
    const row = Math.min(doc.lineCount - 1, Math.max(0, payload.line - 1));
    const range = doc.lineAt(row).range;
    editor.selection = new vscode.Selection(range.start, range.end);
    editor.revealRange(range, vscode.TextEditorRevealType.InCenter);
    const diagnostic = new vscode.Diagnostic(
      range,
      payload.note,
      vscode.DiagnosticSeverity.Information,
    );
    diagnostic.source = "AIHPRA";
    diagnostics.set(doc.uri, [diagnostic]);
  }
  context.subscriptions.push(
    diagnostics,
    vscode.window.registerUriHandler({
      async handleUri(uri) {
        try {
          if (uri.path !== "/review") return;
          const query = new URLSearchParams(uri.query);
          const origin = new URL(query.get("origin"));
          const trusted = vscode.workspace
            .getConfiguration("aihpra")
            .get("trustedOrigins", []);
          if (
            !trusted.includes(origin.origin) ||
            (origin.protocol !== "https:" &&
              !["localhost", "127.0.0.1"].includes(origin.hostname))
          ) {
            throw Error(
              "Add this AIHPRA origin to your user setting aihpra.trustedOrigins before opening a review.",
            );
          }
          const ticket = query.get("ticket");
          if (!/^[A-Za-z0-9_-]{43}$/.test(ticket))
            throw Error("Invalid editor ticket.");
          const response = await fetch(origin.origin + "/api/editor/consume", {
            method: "POST",
            redirect: "error",
            signal: AbortSignal.timeout(8000),
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ ticket }),
          });
          if (!response.ok)
            throw Error(
              "The handoff expired. Open the review again from AIHPRA.",
            );
          const { sealed } = await response.json();
          const bytes = Buffer.from(sealed, "base64");
          const cipher = createDecipheriv(
            "aes-256-gcm",
            Buffer.from(query.get("key"), "base64url"),
            bytes.subarray(0, 12),
          );
          cipher.setAuthTag(bytes.subarray(-16));
          const payload = JSON.parse(
            Buffer.concat([
              cipher.update(bytes.subarray(12, -16)),
              cipher.final(),
            ]).toString("utf8"),
          );
          const doc = await vscode.workspace.openTextDocument({
            content: payload.code,
            language: payload.language,
          });
          await reveal(doc, payload);
          const action = await vscode.window.showInformationMessage(
            "AIHPRA opened the submitted source at its candidate line.",
            "Open matching original…",
          );
          if (action !== "Open matching original…") return;
          const paths = await vscode.window.showOpenDialog({
            canSelectMany: false,
            canSelectFolders: false,
            openLabel: "Review this file",
          });
          if (!paths?.length) return;
          const original = await vscode.workspace.openTextDocument(paths[0]);
          const normalize = (text) => text.replace(/\r\n?/g, "\n");
          if (normalize(original.getText()) !== normalize(payload.code)) {
            throw Error(
              "The chosen file differs from the reviewed source. Upload the current file and review its new line mapping.",
            );
          }
          await reveal(original, payload);
        } catch (error) {
          vscode.window.showErrorMessage("AIHPRA: " + error.message);
        }
      },
    }),
    vscode.workspace.onDidCloseTextDocument((doc) =>
      diagnostics.delete(doc.uri),
    ),
  );
}
module.exports = { activate };
