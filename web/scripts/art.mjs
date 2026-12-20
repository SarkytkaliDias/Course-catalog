// Regenerate only the existing home banner. Course images are WebP assets.
import { writeFileSync, mkdirSync } from "node:fs";
mkdirSync("public/art", { recursive: true });
const { cos, sin, PI } = Math,
  tau = PI * 2;
const colors = [
  ["302284", "7754f5", "d1bbff", "ffffff"],
  ["004737", "0c988e", "68ffe2", "e4fff5"],
  ["8c2807", "eb561e", "ffb851", "fff8d1"],
  ["61247c", "bc44ac", "ffc6e7", "fff3cb"],
  ["0b3772", "1372d7", "88eaff", "fff"],
  ["192469", "4b4ce1", "b383ff", "effffe"],
  ["ae3146", "e65d7c", "ffcabb", "fff"],
  ["303369", "10508b", "56b6ff", "cafbf9"],
  ["00394f", "237494", "6bdbe3", "fafffc"],
  ["533016", "b17523", "ffe180", "fffbf0"],
  ["303543", "67738f", "dbdbff", "ffffff"],
  ["275749", "599251", "beeb78", "fff"],
  ["100c33", "392298", "9680ff", "c9f7ff"],
];
for (const [i, [base, mid, light, hi]] of colors.entries()) {
  if (i !== 12) continue;
  const hero = i === 12;
  let body = "";
  const points = [];
  for (let j = 0; j < 110; j++) {
    const a = (j * tau) / 110;
    let d = "",
      depth = 0;
    for (let k = 0; k <= 120; k++) {
      const b = (k * tau) / 120;
      let x, y, z;
      const mode = i % 6;
      const r = 0.58 + 0.23 * sin((i > 5 ? 4 : 3) * a + 0.6);
      if (mode === 0 || mode === 3) {
        const freq = mode === 0 ? 3 : 5;
        const rad = 1.03 + (hero ? 0.47 : 0.37) * sin(freq * a + 0.5) + 0.46 * cos(b);
        x = rad * cos(a);
        y = rad * sin(a);
        z = 0.68 * cos(freq * a + 0.5) + 0.46 * sin(b);
      } else if (mode === 1) {
        x = (1 + 0.52 * cos(b)) * cos(2 * a);
        y = (1 + 0.52 * cos(b)) * sin(2 * a);
        z = 1.55 * (a / PI - 1) + 0.52 * sin(b);
      } else if (mode === 2) {
        const n = 1.18 - 0.17 * cos(4 * a) + 0.1 * sin(3 * b + a);
        x = n * cos(b);
        y = n * sin(b);
        z = 1.32 * (a / PI - 1) + 0.1 * cos(2 * b);
      } else if (mode === 4) {
        x = 1.25 * cos(b) * sin(a);
        y = 1.25 * sin(b) * sin(a);
        z = 1.25 * cos(a) + 0.32 * cos(5 * b) * sin(a);
      } else {
        x = (1.16 + r * cos(b)) * cos(a);
        y = (1.16 + r * cos(b)) * sin(a);
        z = r * sin(b) + 0.45 * cos(2 * a);
      }
      const Y = y * 0.58 + z * 0.815,
        Z = z * 0.58 - y * 0.815;
      const tilt = hero ? -0.45 : i > 5 ? -0.5 : 0.37;
      const scale = hero ? 100 : 78;
      const px = 210 + (x * cos(tilt) - Y * sin(tilt)) * scale;
      const py = 105 + (x * sin(tilt) + Y * cos(tilt)) * scale;
      depth += Z;
      d += (k ? "L" : "M") + px.toFixed(1) + " " + py.toFixed(1);
    }
    points.push([depth, d, j]);
  }
  for (const [depth, d, j] of points.sort((a, b) => a[0] - b[0])) {
    body +=
      '<path d="' +
      d +
      '" stroke="url(#ink)" fill="#' +
      base +
      '" fill-opacity=".065" opacity="' +
      (0.63 + Math.min(0.35, depth / 550 + 0.18)).toFixed(2) +
      '" stroke-width="' +
      (j % 6 === 0 ? 1.45 : 0.83) +
      '"/>';
  }
  const view = hero ? "-5 -114 456 440" : "0 0 420 210";
  const svg =
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="' +
    view +
    '" preserveAspectRatio="xMidYMid slice"><defs><linearGradient id="ink" x2=".85" y2=".8"><stop stop-color="#' +
    light +
    '"/><stop offset=".45" stop-color="#' +
    hi +
    '"/><stop offset="1" stop-color="#' +
    light +
    '"/></linearGradient><radialGradient id="bg" cx=".77" cy=".22" r=".95"><stop stop-color="#' +
    mid +
    '"/><stop offset="1" stop-color="#' +
    base +
    '"/></radialGradient><pattern id="dot" width="16" height="16" patternUnits="userSpaceOnUse"><circle cx="2" cy="2" r=".7" fill="white" opacity=".24"/></pattern></defs>' +
    (hero
      ? ""
      : '<rect width="420" height="210" fill="url(#bg)"/><rect width="420" height="210" fill="url(#dot)"/>') +
    body +
    "</svg>";
  writeFileSync("public/art/" + i + ".svg", svg);
}
