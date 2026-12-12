// Exercise the shipped offline script, with no browser or network dependencies.
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");
const dir = process.argv[2] || path.resolve(__dirname, "../web");
const read = (file) => fs.readFileSync(path.join(dir, file), "utf8");

const context = {
  clearRect() { this.pixels = null; },
  createImageData(w, h) { return { data: new Uint8ClampedArray(w * h * 4) }; },
  putImageData(image) { this.pixels = image.data; },
};

class Element {
  children = [];
  handlers = {};
  append(child) { this.children.push(child); }
  setAttribute(key, value) { this[key] = value; }
  addEventListener(type, callback) { this.handlers[type] = callback; }
  getContext() { return context; }
}

const nodes = Object.fromEntries([...read("index.html").matchAll(/id="([^"]+)"/g)].map((m) => [m[1], new Element()]));
const document = { getElementById: (id) => nodes[id], createElement: () => new Element() };
const window = {};
vm.runInNewContext(read("data.js") + "\n" + read("app.js"), { window, document });

const { choice, position, next, previous, visual, empty, scale, kept, lost } = nodes;
const counts = [694, 496, 276, 160, 56, 24, 0, 0];
const peak = Math.max(...window.STAGES[0].pixels);
assert.equal(choice.children.length, 8);
assert.equal(choice.value, "0");
const reference = lost.d;
assert.equal(reference, kept.d);
for (const [index, count] of counts.entries()) {
  position.value = String(index);
  position.handlers.input();
  assert.equal(choice.value, String(index));
  assert.equal(previous.disabled, index === 0);
  assert.equal(next.disabled, index === 7);
  assert.equal(visual.hidden, count === 0);
  assert.equal(scale.hidden, count === 0);
  assert.equal(empty.hidden, count > 0);
  assert.equal(nodes.retained.textContent, count + " kept");
  assert.equal(nodes.removed.textContent, (694 - count) + " lost");
  assert.equal(lost.d, reference);
  assert.equal(kept.d.split("M").length - 1, count * 2);
  if (count === 0) {
    assert.equal(context.pixels, null);
    assert.equal(nodes.chi.textContent, "No fit");
    continue;
  }

  // Both axes use the same units, with +v upward. Conjugate points have equal length.
  const [u, v] = window.STAGES[index].uv[0];
  const [x, y, oppositeX, oppositeY] = kept.d.match(/^M([^ ]+) ([^h]+)h0M([^ ]+) ([^h]+)h0/).slice(1).map(Number);
  assert.ok(Math.abs(x - u / 5e7) < 1e-9 && Math.abs(y + v / 5e7) < 1e-9);
  assert.equal(oppositeX, -x);
  assert.equal(oppositeY, -y);

  // A sparse fit must not be stretched back to white by a per-stage normalization.
  const image = window.STAGES[index].pixels;
  const brightest = image.indexOf(Math.max(...image));
  const blue = context.pixels[brightest * 4 + 2];
  assert.ok(Math.abs(blue - Math.max(0, 2 * image[brightest] / peak - 1) * 255) <= 0.5);
}
choice.value = "0";
choice.handlers.change();
assert.ok(previous.disabled && !visual.hidden && context.pixels);
next.handlers.click();
assert.equal(position.value, "1");
previous.handlers.click();
assert.equal(position.value, "0");
console.log("Passed station selection, calibrated colors, coverage geometry and no-data transitions.");
