"use strict";

const stages = window.STAGES;
const byId = (id) => document.getElementById(id);
const select = byId("choice");
const slider = byId("position");
const canvas = byId("visual");
const context = canvas.getContext("2d");
const peak = Math.max(...stages[0].pixels);
const names = {
  AA: "ALMA", AP: "APEX", AZ: "SMT", JC: "JCMT",
  LM: "LMT", PV: "IRAM 30 m", SM: "SMA",
};
const notes = [
  "All seven stations contribute to this fit. The brightest pixel here sets the scale for every image.",
  "Removing the IRAM 30 m telescope in Spain drops 198 measurements, including the outermost east–west samples.",
  "Removing the Large Millimeter Telescope in Mexico leaves 56 closure phases, down from 168.",
  "With ALMA removed, APEX is the only remaining Chilean station. This is the last fit with closure phases.",
  "JCMT and SMA share a site in Hawaii. Their short baseline falls below the cutoff, so the three stations form no usable closure triangle.",
  "Only Arizona and Hawaii remain. The fit uses 24 amplitude measurements along one baseline.",
  "The telescope in Arizona has no partner. Interferometry needs at least one station pair.",
  "All seven stations have been removed. The gray tracks show the original sampling pattern.",
];

function paintMap(stage) {
  canvas.hidden = !stage.pixels;
  byId("scale").hidden = !stage.pixels;
  byId("empty").hidden = Boolean(stage.pixels);
  context.clearRect(0, 0, 48, 48);
  if (!stage.pixels) return;

  const image = context.createImageData(48, 48);
  // The afmhot transfer function uses the same full-array peak at every stage.
  stage.pixels.forEach((value, i) => {
    const t = 2 * value / peak;
    image.data.set([255 * t, 255 * (t - 0.5), 255 * (t - 1), 255], i * 4);
  });
  context.putImageData(image, 0, 0);
  canvas.setAttribute("aria-label", "Restored intensity, " + stage.stations.length + " stations, peak-normalized to the full array");
}

// Mirror each sample through the origin. SVG round line caps draw the dots.
// The axes cover ±9 billion wavelengths at 20 viewBox units per Gλ.
function plot(samples) {
  return samples.map(([u, v]) => {
    const x = u * 20 / 1e9;
    const y = -v * 20 / 1e9;
    return "M" + x + " " + y + "h0M" + -x + " " + -y + "h0";
  }).join("");
}

function label(stage) {
  const n = stage.stations.length;
  const last = stage.removed.at(-1);
  return n + (n === 1 ? " station" : " stations") +
    (last ? " (−" + names[last] + ")" : " (full array)");
}

function show(index) {
  const stage = stages[index];
  select.value = slider.value = String(index);
  slider.setAttribute("aria-valuetext", index + " removed, " + stage.stations.length + " remaining");
  byId("previous").disabled = index === 0;
  byId("next").disabled = index === stages.length - 1;
  paintMap(stage);

  byId("kept").setAttribute("d", plot(stage.uv));
  const count = stage.uv.length;
  const removed = stages[0].uv.length - count;
  byId("retained").textContent = count + " kept";
  byId("removed").textContent = removed + " lost";
  byId("plot-title").textContent = count + " sampled spatial frequencies and their reflections, " + removed + " removed";
  byId("caption").textContent = count + " visibilities" + (index === 7 ? " (no stations)" : "");
  byId("note").textContent = notes[index];
  byId("closure").textContent = stage.closure_phases;
  byId("chi").textContent = stage.amp === null ? "No fit" : stage.amp.toFixed(3);
  byId("stations").textContent = stage.stations.map((code) => names[code]).join(", ") || "None";
}

stages.forEach((stage, index) => {
  const option = document.createElement("option");
  option.value = String(index);
  option.textContent = label(stage);
  select.append(option);
});
select.addEventListener("change", () => show(Number(select.value)));
slider.addEventListener("input", () => show(Number(slider.value)));
byId("previous").addEventListener("click", () => show(Number(slider.value) - 1));
byId("next").addEventListener("click", () => show(Number(slider.value) + 1));
byId("lost").setAttribute("d", plot(stages[0].uv));
show(0);
