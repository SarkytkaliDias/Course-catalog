// Separate disposable accounts, keyless mock provider. Run against a development stack.
const { chromium } = require("playwright");
const { randomBytes } = require("node:crypto");
const { join } = require("node:path");
const { mkdirSync } = require("node:fs");
const assert = require("node:assert/strict");
const baseURL = process.env.WEB_URL || "http://localhost:3000",
  dir = process.env.SHOTS || "ui-results";
mkdirSync(dir, { recursive: true });
(async () => {
  const browser = await chromium.launch({ executablePath: process.env.CHROME_PATH || undefined });
  try {
    for (const width of [360, 1280]) {
      const page = await browser.newPage({
        baseURL,
        viewport: { width, height: width === 360 ? 820 : 900 },
        permissions: ["clipboard-read", "clipboard-write"],
      });
      page.setDefaultTimeout(12000);
      const issues = [];
      const btn = (name) => page.getByRole("button", { name, exact: true });
      page.on("pageerror", (e) => issues.push(e.message));
      page.on("dialog", (d) => d.accept("Sakuga workshop"));
      page.on("request", (r) => {
        if (!r.url().startsWith(baseURL + "/") || r.headers().authorization)
          issues.push("unexpected request " + new URL(r.url()).pathname);
      });
      async function shot(label) {
        await page.waitForTimeout(250);
        await page.screenshot({ path: join(dir, width + "-" + label + ".png"), fullPage: true });
        assert.equal(await page.evaluate(() => document.documentElement.scrollWidth - innerWidth), 0);
        console.log("ok", width, label, "overflow 0");
      }
      async function history() {
        if (width === 360) await btn("Chat history").click();
      }
      try {
        await page.goto("/tracks");
        assert.equal(await page.locator(".course").count(), 10);
        await shot("tracks");
        await page.goto("/register?next=/chat");
        await page.getByLabel("Full name").fill("Studio Tester");
        await page
          .getByLabel("Email address")
          .fill("check-" + randomBytes(6).toString("hex") + "@example.test");
        await page.locator("input[name=password]").fill("local test phrase only");
        await btn("Create account").click();
        await page.waitForURL("**/chat");
        await page.getByText("Mock · Offline").waitFor();
        await shot("welcome");
        await page.getByText("Walk through code").click();
        await btn("Send message").click();
        await page.locator(".tTyping").waitFor();
        await page.locator("pre code").waitFor();
        await btn("Copy code").click();
        assert.match(await page.evaluate(() => navigator.clipboard.readText()), /def mean/);
        await page.getByLabel("Response language").selectOption("ru");
        await btn("Regenerate").click();
        await page
          .getByText(/Функция задаёт/)
          .last()
          .waitFor();
        await btn("Regenerate").waitFor();
        assert.equal(await page.locator(".tAnswer").count(), 1);
        await shot("code");
        await history();
        await page.locator('[aria-label^="Rename "]').first().click();
        await page.getByText("Sakuga workshop", { exact: true }).waitFor();
        await btn("New chat").click();
        await page.goto("/courses/anime-sakuga");
        await shot("sakuga");
        const first = await page
          .locator('a[href*="/courses/anime-sakuga/lessons/"]')
          .first()
          .getAttribute("href");
        await page.goto(first);
        await page.waitForFunction(() => document.querySelector("video")?.readyState >= 1);
        assert.ok(await page.locator("video").evaluate((v) => Math.abs(v.duration - 18) < 0.5));
        assert.equal(await page.locator('a[rel*="noreferrer"][target="_blank"]').count(), 1);
        await shot("materials");
        await page.getByRole("link", { name: "Ask AI Tutor" }).click();
        await page.locator(".tLesson").waitFor();
        await page
          .getByLabel("Message", { exact: true })
          .fill("Make a plan for anime sakuga in 25 minutes.");
        await btn("Send message").click();
        await btn("Regenerate").waitFor();
        assert.ok((await page.locator(".md").innerText()).includes("Pose the action"));
        await page.locator('.md a[href="/courses/anime-sakuga"]').waitFor();
        await shot("chat");
        await page.reload();
        await history();
        await page.getByText("Sakuga workshop", { exact: true }).click();
        await page.locator("pre code").waitFor();
        await history();
        await btn("Delete Sakuga workshop").click();
        await page.getByText("Sakuga workshop", { exact: true }).waitFor({ state: "detached" });
        assert.equal(await page.locator(".tName").count(), 1);
        console.log(
          "ok",
          width,
          "history after reload, rename, delete, copy, stream, regenerate, lesson context"
        );
        assert.deepEqual(issues, []);
      } catch (e) {
        await page.screenshot({ path: join(dir, width + "-chat-failure.png"), fullPage: true });
        console.error("FAIL", width, e.message, issues);
        process.exitCode = 1;
      } finally {
        await page.close();
      }
    }
  } finally {
    await browser.close();
  }
})().catch((e) => {
  console.error(e);
  process.exitCode = 1;
});
