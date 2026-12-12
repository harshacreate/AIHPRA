import test from "node:test";
import assert from "node:assert/strict";
import { locate } from "../site/source.mjs";
test("source correlations preserve exact lines and use control-specific patterns", () => {
  assert.deepEqual(
    locate(
      "mixed",
      'const x = 1;\n<script src="http://assets.example/a.js"></script>',
    ).map((x) => x.line),
    [2],
  );
  assert.deepEqual(locate("hsts", 'console.log("unrelated")'), []);
});
test("header mapping is a candidate, never a runtime verdict", () => {
  const [match] = locate(
    "hsts",
    '\nres.setHeader("Strict-Transport-Security", value);',
  );
  assert.equal(match.line, 2);
  assert.match(match.reason, /configuration/i);
});
