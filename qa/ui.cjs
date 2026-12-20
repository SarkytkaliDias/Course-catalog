// Requires Playwright plus a local Chromium installation. Only run on an isolated development stack.
const { chromium } = require("playwright");
const { mkdirSync } = require("node:fs");
const { join } = require("node:path");
const dir = process.env.SHOTS || "ui-results",
  base = process.env.WEB_URL || "http://localhost:3000";
const assert = require("node:assert/strict");
mkdirSync(dir, { recursive: true });
(async () => {
  const browser = await chromium.launch({
    executablePath: process.env.CHROME_PATH || undefined,
    headless: true,
  });
  try {
    for (const width of [360, 1280]) {
      const context = await browser.newContext({
        viewport: { width, height: width === 360 ? 820 : 900 },
        baseURL: base,
      });
      const page = await context.newPage();
      page.setDefaultTimeout(9000);
      const errors = [];
      page.on("pageerror", (err) => errors.push(err.message));
      page.on("console", (msg) => {
        if (msg.type() === "error") console.log("console", msg.text().slice(0, 130));
      });
      const shot = async (name) => {
        await page.waitForTimeout(450);
        await page.screenshot({ path: join(dir, width + "-" + name + ".png"), fullPage: true });
        const overflow = await page.evaluate(() => document.documentElement.scrollWidth - innerWidth);
        console.log(
          width,
          name,
          "overflow",
          overflow,
          "heading",
          await page.locator("h1").first().textContent()
        );
        assert.equal(overflow, 0, name);
        assert.equal(await page.getByText("Connection interrupted").count(), 0);
      };
      const go = async (url, name) => {
        await page.goto(url);
        await page.locator("h1").first().waitFor();
        await shot(name);
      };
      const login = async (name, pass) => {
        await page.getByLabel("Email address").fill(name + "@example.com");
        await page.getByLabel("Password").fill(pass);
        await page.getByRole("button", { name: "Sign in", exact: true }).click();
        await page.waitForURL("**/my-courses");
      };
      try {
        await go("/", "home");
        await go("/courses", "catalog");
        await page.getByRole("combobox", { name: "Level" }).selectOption("beginner");
        await page.waitForURL(/level=beginner/);
        await page.locator(".level.beginner").first().waitFor();
        await go("/courses/modern-frontend", "detail");
        await go("/login?next=https://evil.example", "signin");
        await login("aigerim", "nexus-local-class");
        await page.getByRole("heading", { name: "My courses" }).waitFor();
        await shot("mine");
        await go("/courses/modern-frontend", "student");
        await page.getByText("● online").waitFor();
        await page.getByRole("link", { name: "Continue", exact: true }).click();
        await page.locator("video").waitFor();
        await page.waitForFunction(() => document.querySelector("video")?.readyState >= 1);
        console.log(
          "Video",
          await page.locator("video").evaluate((v) => ({ duration: v.duration, start: v.currentTime }))
        );
        assert.ok(await page.locator("video").evaluate((v) => Math.abs(v.currentTime - 3) < 0.4));
        await shot("video");
        await go("/assistant", "assistant");
        await page.getByRole("button", { name: "Semantic search" }).click();
        await page.getByLabel("Search by meaning").fill("browser interfaces");
        await page.getByRole("button", { name: "Search", exact: true }).click();
        await page.locator("a.result").first().waitFor();
        await shot("results");
        await go("/admin/courses", "denied");
        await page.getByText("Insufficient permissions").waitFor();
        await go("/account", "account");
        await page.getByRole("button", { name: "Sign out" }).click();
        await page.waitForURL("**/login");
        await login("admin", "nexus-local-admin");
        await go("/admin/courses", "admin");
        await go("/admin/courses/modern-frontend/lessons", "lessons");
        await page.getByRole("button", { name: "New lesson" }).click();
        await shot("form");
        assert.deepEqual(errors, []);
      } catch (err) {
        await page.screenshot({ path: join(dir, width + "-failure.png") });
        console.log("FAIL", width, err.message.slice(0, 600), errors);
        process.exitCode = 1;
      }
      await context.close();
    }
  } finally {
    await browser.close();
  }
})().catch((err) => {
  console.error(err);
  process.exitCode = 1;
});
