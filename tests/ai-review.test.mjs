// The reviewer must treat facts from uploaded documents as verified (overnight spec, phase 3).
import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
const ai = fs.readFileSync("api/ai.js", "utf8");
const app = fs.readFileSync("cemp/index.html", "utf8");
test("review prompt never calls uploaded facts unverifiable", () => {
  assert.match(ai, /Documents on file[^\n]*never call them unverifiable/);
});
test("the app sends uploaded-document facts under 'Documents on file'", () => {
  assert.match(app, /Documents on file/);
});
