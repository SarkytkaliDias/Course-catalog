// Use only on a local development seed. Each run registers its own test users.
const { chromium } = require("playwright");
const { randomBytes } = require("node:crypto");
const { join } = require("node:path");
const { mkdirSync, readFileSync } = require("node:fs");
const assert = require("node:assert/strict");
const baseURL = process.env.WEB_URL || "http://localhost:3000",
  dir = process.env.SHOTS || "ui-results";
const button = (page, name) => page.getByRole("button", { name, exact: true });
const link = (page, name) => page.getByRole("link", { name, exact: true });
mkdirSync(dir, { recursive: true });
(async () => {
  const browser = await chromium.launch({ executablePath: process.env.CHROME_PATH || undefined });
  try {
    for (const width of [360, 1280]) {
      const options = { baseURL, viewport: { width, height: width === 360 ? 820 : 920 } };
      const page = await browser.newPage(options),
        publicPage = await browser.newPage(options),
        admin = await browser.newPage(options);
      const identity = "check-" + randomBytes(6).toString("hex") + "@example.test";
      const pass = randomBytes(16).toString("hex");
      const issues = [];
      for (const p of [page, publicPage, admin]) {
        p.setDefaultTimeout(12000);
        p.on("pageerror", (e) => issues.push(e.message));
        p.on("request", (r) => {
          if (!r.url().startsWith(baseURL + "/") || r.headers().authorization)
            issues.push("unexpected request " + new URL(r.url()).pathname);
        });
      }
      async function shot(p, label) {
        await p.evaluate(() => window.scrollTo({ top: 0, behavior: "instant" }));
        await p.waitForTimeout(280);
        const overflow = await p.evaluate(() => document.documentElement.scrollWidth - innerWidth);
        assert.equal(overflow, 0, label);
        await p.screenshot({ path: join(dir, width + "-" + label + ".png"), fullPage: true });
        console.log("ok", width, label, "overflow", overflow);
      }
      const save = async (label) => {
        const download = page.waitForEvent("download");
        await link(page, "Download PDF").click();
        const item = await download;
        assert.match(item.suggestedFilename(), /^NEXUS-[\w-]{22}\.pdf$/);
        const target = join(dir, width + "-" + label + ".pdf");
        await item.saveAs(target);
        assert.ok(readFileSync(target).subarray(0, 5).toString() === "%PDF-");
      };
      try {
        await page.goto("/register?next=/account");
        await page.getByLabel("Full name").fill("Test Learner");
        await page.getByLabel("Email address").fill(identity);
        await page.locator("input[name=password]").fill(pass);
        await button(page, "Create account").click();
        await page.waitForURL((url) => url.pathname === "/account");
        await button(page, "Edit profile").waitFor();
        await button(page, "Edit profile").click();
        await page.getByLabel("Full name").fill("Әсел Сапар");
        await page
          .locator("textarea[name=bio]")
          .fill("Animation student exploring motion, timing and visual storytelling.");
        await button(page, "Save changes").click();
        await page.getByRole("heading", { name: "Әсел Сапар" }).waitFor();
        await button(page, "Change avatar").click();
        await button(page, "Use owl").click();
        await shot(page, "avatar-picker");
        await button(page, "Save avatar").click();
        await page.locator('.acctPortrait .portrait[style*="owl.webp"]').waitFor();
        await button(page, "Change avatar").click();
        await page
          .locator("input[type=file]")
          .setInputFiles({ name: "bad.png", mimeType: "image/png", buffer: Buffer.from("bad") });
        await button(page, "Save avatar").click();
        await page.locator('dialog [role="alert"]').waitFor();
        await page
          .locator("input[type=file]")
          .setInputFiles(join(__dirname, "../web/public/avatars/fox.webp"));
        await button(page, "Save avatar").click();
        await page.locator('.acctPortrait .portrait[style*="/api/account/avatar"]').waitFor();
        await page.reload();
        await page.getByRole("heading", { name: "Әсел Сапар" }).waitFor();
        const photo = await page.request.get("/api/account/avatar");
        assert.equal(photo.status(), 200);
        assert.equal(photo.headers()["content-type"], "image/webp");
        assert.equal((await publicPage.request.get("/api/account/avatar")).status(), 401);
        await shot(page, "profile-empty");
        await page.goto("/courses/anime-sakuga");
        await button(page, "Enroll").click();
        await button(page, "Cancel enrollment").waitFor();
        const lessons = await page
          .locator('ol a[href*="/lessons/"]')
          .evaluateAll((links) => links.map((a) => a.getAttribute("href")));
        assert.equal(lessons.length, 3);
        for (const [index, href] of lessons.entries()) {
          await page.goto(href);
          await button(page, "Mark completed").click();
          await button(page, "Completed").waitFor();
          if (index < 2) {
            await page.goto("/account");
            await page.getByText(index === 0 ? "33%" : "66%", { exact: true }).waitFor();
            assert.deepEqual(await page.locator(".acctStats strong").allTextContents(), [
              "1",
              "0",
              String(index + 1),
            ]);
            assert.equal(await link(page, "Download PDF").count(), 0);
          }
        }
        await page.goto("/courses/anime-sakuga");
        await link(page, "Download PDF").waitFor();
        await save("from-course");
        await page.goto("/account");
        await link(page, "Download PDF").waitFor();
        await save("from-profile");
        assert.deepEqual(await page.locator(".acctStats strong").allTextContents(), ["0", "1", "3"]);
        await page.getByText("100%", { exact: true }).waitFor();
        console.log("ok", width, "active, completed, lesson totals, 33%, 66%, 100% and no early PDF");
        await shot(page, "profile");
        const verify = await link(page, "Verify").getAttribute("href");
        assert.match(verify, /^\/certificates\/[\w-]{22}$/);
        await publicPage.goto(verify);
        await publicPage.locator("dd").first().waitFor();
        assert.equal(await publicPage.locator("dd").count(), 3);
        const body = await publicPage.locator("body").innerText();
        assert.ok(
          body.includes("Әсел Сапар") &&
            body.includes("Anime Animation & Sakuga") &&
            !body.includes(identity) &&
            !body.includes("Animation student")
        );
        await shot(publicPage, "verify");
        await admin.goto("/login?next=/admin/certificates");
        await admin.getByLabel("Email address").fill("admin@example.com");
        await admin.locator("input[name=password]").fill("nexus-local-admin");
        await button(admin, "Sign in").click();
        const entry = admin.locator("article").filter({ hasText: verify.split("/").pop() });
        admin.once("dialog", (d) => d.accept());
        await button(entry, "Revoke").click();
        await entry.getByText("Revoked").waitFor();
        await publicPage.reload();
        await publicPage.getByText("Certificate unavailable").waitFor();
        assert.equal((await page.request.get("/api" + verify + "/pdf")).status(), 404);
        await page.reload();
        await page.getByText("Revoked", { exact: true }).waitFor();
        await button(page, "Change password").click();
        await page.locator("input[name=currentPassword]").fill(pass);
        const newPass = randomBytes(16).toString("hex");
        await page.locator("input[name=newPassword]").fill(newPass);
        await page.locator("input[name=confirm]").fill(newPass);
        await button(page, "Update password").click();
        await page.waitForURL((u) => u.pathname === "/login");
        assert.equal((await page.request.get("/api/account/avatar")).status(), 401);
        await page.getByLabel("Email address").fill(identity);
        await page.locator("input[name=password]").fill(newPass);
        await button(page, "Sign in").click();
        await page.waitForURL((url) => url.pathname === "/account");
        await button(page, "Edit profile").waitFor();
        await page.goto("/courses/anime-sakuga");
        page.once("dialog", (d) => d.accept());
        await button(page, "Cancel enrollment").click();
        await button(page, "Enroll").waitFor();
        assert.deepEqual(issues, []);
        console.log(
          "ok",
          width,
          "profile, avatar, 2 PDF downloads, public proof, revocation and password rotation"
        );
      } catch (e) {
        console.log("FAIL", width, e.message, issues);
        process.exitCode = 1;
        for (const [p, name] of [
          [page, "student"],
          [publicPage, "public"],
          [admin, "admin"],
        ])
          await p.screenshot({ path: join(dir, width + "-" + name + "-fail.png"), fullPage: true });
      } finally {
        await page.close();
        await publicPage.close();
        await admin.close();
      }
    }
  } finally {
    await browser.close();
  }
})().catch((e) => {
  console.error(e);
  process.exitCode = 1;
});
