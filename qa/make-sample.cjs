// Optional asset build, independent from application startup. Run from repository root.
const { chromium } = require("playwright");
const { spawn } = require("node:child_process");
const { once } = require("node:events");
const { statSync } = require("node:fs");
const out = process.env.SAMPLE_OUT || "api/seed/sample.mp4";
(async () => {
  const browser = await chromium.launch({
    headless: true,
    executablePath: process.env.CHROME_PATH || undefined,
  });
  const page = await browser.newPage({ viewport: { width: 960, height: 540 } });
  await page.setContent('<style>body{margin:0}</style><canvas width="960" height="540"></canvas>');
  const ff = spawn(
    process.env.FFMPEG || "ffmpeg",
    [
      "-v",
      "error",
      "-y",
      "-f",
      "image2pipe",
      "-framerate",
      "20",
      "-i",
      "pipe:0",
      "-c:v",
      process.env.ENCODER || "libx264",
      "-pix_fmt",
      "yuv420p",
      "-b:v",
      "360k",
      "-g",
      "40",
      "-movflags",
      "+faststart",
      out,
    ],
    { stdio: ["pipe", "inherit", "inherit"] }
  );
  const closed = once(ff, "close");
  try {
    for (let i = 0; i < 160; i++) {
      const data = await page.evaluate((i) => {
        const c = document.querySelector("canvas"),
          g = c.getContext("2d");
        const gradient = g.createLinearGradient(0, 0, 960, 540);
        gradient.addColorStop(0, "#10112c");
        gradient.addColorStop(1, "#342474");
        g.fillStyle = gradient;
        g.fillRect(0, 0, 960, 540);
        function rect(x, y, w, h, r, color) {
          g.fillStyle = color;
          g.beginPath();
          g.roundRect(x, y, w, h, r);
          g.fill();
        }
        function text(x, y, s, size, color = "#fff", weight = 600) {
          g.font = weight + " " + size + "px Arial";
          g.fillStyle = color;
          g.fillText(s, x, y);
        }
        for (let x = 0; x < 960; x += 24)
          for (let y = 0; y < 540; y += 24) rect(x, y, 1.5, 1.5, 1, "#ffffff26");
        const n = Math.floor(i / 40),
          t = (i % 40) / 40;
        text(64, 62, "NEXUS  /  ACADEMY", 17, "#baaaff", 700);
        text(775, 62, "WEB   •   01", 16, "#ded8ff");
        text(64, 144, "How a web request works", 45);
        const x = [160, 480, 800],
          a = [0, 1, 2, 1][n],
          b = [1, 2, 1, 0][n];
        rect(152, 267, 650, 3, 1, "#8372c7");
        for (let j = 0; j < 3; j++) {
          rect(x[j] - 96, 220, 192, 96, 16, j === a ? "#7850ea" : "#403572");
          g.font = "600 23px Arial";
          const s = ["Browser", "API", "Database"][j];
          text(x[j] - g.measureText(s).width / 2, 276, s, 23);
        }
        const speed = t * t * (3 - 2 * t),
          dir = Math.sign(b - a);
        const pos = x[a] + dir * (102 + speed * 116);
        rect(pos - 8, 260, 16, 16, 8, "#72ffe6");
        text(64, 409, "0" + (n + 1), 23, "#72ffe6");
        text(
          118,
          409,
          [
            "The browser requests a course.",
            "The API asks for its lessons.",
            "The database returns the rows.",
            "The API sends the result to the browser.",
          ][n],
          24,
          "#f4f2ff",
          500
        );
        rect(64, 454, 832, 4, 2, "#ffffff24");
        rect(64, 454, (832 * (i + 1)) / 160, 4, 2, "#baa6ff");
        return c.toDataURL().split(",")[1];
      }, i);
      if (!ff.stdin.write(Buffer.from(data, "base64"))) await once(ff.stdin, "drain");
    }
    ff.stdin.end();
    const [code] = await closed;
    if (code || statSync(out).size > 512000) throw Error("Sample build failed or exceeded 500 KiB");
    console.log("Sample bytes", statSync(out).size);
  } finally {
    await browser.close();
  }
})().catch((e) => {
  console.error(e);
  process.exitCode = 1;
});
