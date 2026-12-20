// Build the original silent micro-lessons. Requires Playwright and FFmpeg only at authoring time.
const { chromium } = require("playwright");
const { spawn } = require("node:child_process");
const { once } = require("node:events");
const fs = require("node:fs");
const tracks = require("../api/seed/tracks.json");
const folder = "api/seed/clips";
fs.mkdirSync(folder, { recursive: true });
async function clip(page, track, n, index) {
  const file = folder + "/" + track.id + "-" + (n + 1) + ".mp4";
  const cover = fs.readFileSync("web/public/art/" + (index + 12) + ".webp").toString("base64");
  await page.evaluate(async (src) => {
    const img = document.querySelector("img");
    img.src = "data:image/webp;base64," + src;
    await img.decode();
  }, cover);
  const ff = spawn(
    process.env.FFMPEG || "ffmpeg",
    [
      "-v",
      "error",
      "-y",
      "-f",
      "image2pipe",
      "-framerate",
      "8",
      "-i",
      "pipe:0",
      "-c:v",
      process.env.ENCODER || "libx264",
      "-pix_fmt",
      "yuv420p",
      "-b:v",
      "260k",
      "-g",
      "24",
      "-movflags",
      "+faststart",
      file,
    ],
    { stdio: ["pipe", "inherit", "inherit"] }
  );
  const done = once(ff, "close");
  const frames = 144;
  for (let i = 0; i < frames; i++) {
    const data = await page.evaluate(
      ({ i, n, title, lesson, frames }) => {
        const c = document.querySelector("canvas"),
          g = c.getContext("2d");
        function draw(text, x, y, size, color, weight = 600, width = 858) {
          g.fillStyle = color;
          g.font = weight + " " + size + "px Arial";
          g.fillText(text, x, y, width);
        }
        g.fillStyle = "#11152a";
        g.fillRect(0, 0, 960, 540);
        g.save();
        g.beginPath();
        g.rect(0, 0, 960, 135);
        g.clip();
        g.drawImage(document.querySelector("img"), 0, -156 + i / 5, 960, 455);
        g.restore();
        g.fillStyle = "#11152a";
        g.fillRect(0, 0, 230, 45);
        draw("NEXUS    /    ACADEMY", 20, 29, 17, "#fff");
        draw(title + "    /    0" + (n + 1), 49, 179, 19, "#bcaeff");
        draw(lesson.title, 48, 238, 42, "#fff", 700);
        const tryIt = i >= 64;
        draw(tryIt ? "02    TRY IT YOURSELF" : "01    THE IDEA", 50, 301, 18, "#6ff2d6");
        let line = "",
          y = 358;
        g.font = "500 29px Arial";
        for (const w of (tryIt ? lesson.practice : lesson.idea).split(" ")) {
          if (g.measureText(line + w).width > 855) {
            draw(line, 49, y, 29, "white", 500);
            line = "";
            y += 39;
          }
          line += w + " ";
        }
        draw(line, 49, y, 29, "white", 500);
        if (y > 488) throw Error("Content overflow");
        g.fillStyle = "#373756";
        g.fillRect(50, 507, 860, 5);
        g.fillStyle = "#9d84ff";
        g.fillRect(50, 507, (860 * (i + 1)) / frames, 5);
        return c.toDataURL("image/jpeg", 0.94).split(",")[1];
      },
      { i, n, title: track.title, lesson: track.lessons[n], frames }
    );
    if (!ff.stdin.write(Buffer.from(data, "base64"))) await once(ff.stdin, "drain");
  }
  ff.stdin.end();
  const [code] = await done;
  if (code !== 0 || fs.statSync(file).size < 1000) throw Error("Encoding failed");
  console.log(file, fs.statSync(file).size);
}
(async () => {
  const browser = await chromium.launch({ executablePath: process.env.CHROME_PATH || undefined });
  try {
    const page = await browser.newPage();
    await page.setContent('<img><canvas width="960" height="540"></canvas>');
    for (const [index, track] of tracks.entries())
      for (let n = 0; n < 3; n++) await clip(page, track, n, index);
  } finally {
    await browser.close();
  }
})().catch((e) => {
  console.error(e);
  process.exitCode = 1;
});
