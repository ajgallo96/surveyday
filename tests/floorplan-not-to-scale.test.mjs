// The floor plan is a diagram, not to scale: no review check or map label may depend on its measured size.
import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
const src = fs.readFileSync(new URL("../cemp/index.html", import.meta.url), "utf8");
test("no size checks or square-foot labels from the drawing", () => {
  for (const bad of ["The floor plan measures", "Cooled area doesn't match", "this floor plan measures", "areaSqft(s,k)+\" sq ft", "Math.round(A)} sq ft", "Use ${cool} sq ft in my plan", "d2._coolAuto=true"])
    assert.ok(!src.includes(bad), bad);
});
