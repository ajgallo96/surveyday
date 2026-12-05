// The builder ships as one file: cemp/companion.js (the fire safety plan and EECP writers) must be copied into
// cemp/index.html by qa/tools/inline_companion.py whenever it changes.
import test from "node:test";
import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
test("cemp/index.html carries the current cemp/companion.js", () => {
  assert.doesNotThrow(() => execFileSync("python3", ["qa/tools/inline_companion.py", "--check"], { stdio: "pipe" }));
});
