// End-to-end browser coverage with isolated records. Never use a production database.
const { chromium } = require("playwright");
const { randomBytes } = require("node:crypto");
const assert = require("node:assert/strict");
const { join } = require("node:path");
const baseURL = process.env.WEB_URL || "http://localhost:3000";
const id = "check-" + randomBytes(6).toString("hex");
const title = "Validation " + id;
const file = join(__dirname, "../api/seed/sample.mp4");
const button = (p, name) => p.getByRole("button", { name, exact: true });
const nav = (p, name) => p.getByRole("link", { name, exact: true });
const field = (p, name) => p.getByLabel(name, { exact: true });

(async () => {
  const browser = await chromium.launch({
    executablePath: process.env.CHROME_PATH || undefined,
    headless: true,
  });
  const admin = await browser.newPage({ baseURL }),
    student = await browser.newPage({ baseURL });
  for (const p of [admin, student]) {
    p.setDefaultTimeout(12000);
    p.on("dialog", (d) => d.accept());
    p.on("pageerror", (err) => console.log("Client error", err.message));
  }
  try {
    await admin.goto("/login?next=/admin/courses");
    await field(admin, "Email address").fill("admin@example.com");
    await field(admin, "Password").fill("nexus-local-admin");
    await button(admin, "Sign in").click();
    await button(admin, "New course").click();
    await field(admin, "Course ID").fill(id);
    await field(admin, "Title").fill(title);
    await button(admin, "Save course").click();
    const row = admin.locator("tr").filter({ hasText: title });
    await nav(row, "Lessons").click();
    await button(admin, "New lesson").click();
    await field(admin, "Title").fill("CPU and memory");
    await admin.locator("textarea[name=resources]").fill("https://www.youtube.com/channel/UCkIccKaHDGA8lYVmUerLhag");
    await button(admin, "Save lesson").click();
    const fileInput = admin.locator("input[type=file]");
    await fileInput.setInputFiles({
      name: "bad.mp4",
      mimeType: "video/mp4",
      buffer: Buffer.from("<html>"),
    });
    await button(admin.locator("form"), "Upload video").click();
    await admin.getByText("Choose an MP4 or WebM file").first().waitFor();
    await admin.getByText("No video · Draft").waitFor();
    await fileInput.setInputFiles(file);
    await button(admin.locator("form"), "Upload video").click();
    await button(admin, "Replace video").waitFor();
    if (process.env.SHOTS)
      await admin.screenshot({ path: join(process.env.SHOTS, "upload-success.png") });
    console.log("ok admin course + lesson, 415 preserves draft, second request attaches MP4");
    await button(admin, "Edit").click();
    assert.equal(await admin.locator("textarea[name=resources]").inputValue(), "https://www.youtube.com/channel/UCkIccKaHDGA8lYVmUerLhag");
    console.log("ok resource URL persisted on lesson edit");
    await field(admin, "Title").fill("CPU and memory revised");
    await button(admin, "Save lesson").click();
    await admin.getByText("CPU and memory revised").first().waitFor();
    await admin.goto("/courses/" + id);
    await admin.getByText("● online").waitFor();
    await student.goto("/register?next=/courses/" + id);
    await field(student, "Full name").fill("Flow Tester");
    await field(student, "Email address").fill(id + "@example.test");
    await student.locator("input[name=password]").fill("qa temporary phrase here");
    await button(student, "Create account").click();
    await student.waitForURL((url) => url.pathname === "/courses/" + id);
    const cookies = await student.context().cookies();
    const session = cookies.find((c) => c.name === "session");
    assert.ok(
      session?.httpOnly &&
        session?.secure &&
        session.sameSite === "Lax" &&
        /^[0-9a-f]{64}$/.test(session.value)
    );
    assert.equal(await student.evaluate(() => document.cookie.includes("session=")), false);
    await button(student, "Add to favorites").click();
    await button(student, "Remove from favorites").waitFor();
    await student.goto("/favorites");
    await student.getByText(title).first().click();
    await button(student, "Remove from favorites").click();
    await button(student, "Add to favorites").waitFor();
    console.log("ok register, server session attributes, favorites add/list/remove");
    await student.getByText("CPU and memory revised").click();
    await student.getByText("Enrollment required").waitFor();
    await button(student, "Enroll").click();
    await admin.getByText("1 enrolled").waitFor();
    const v = student.locator("video");
    await v.waitFor();
    await student.waitForFunction(() => document.querySelector("video")?.readyState >= 1);
    assert.equal(await student.locator('a[href="https://www.youtube.com/channel/UCkIccKaHDGA8lYVmUerLhag"]').count(),1);
    console.log("ok video metadata and supplemental link");
    if(process.env.QA_LARGE_VIDEO==="1"){
      // Append an ISO BMFF free box. Only the disposable course is modified.
      const box=Buffer.alloc(11*1024*1024);
      box.writeUInt32BE(box.length);box.write("free",4);
      const data=Buffer.concat([require("node:fs").readFileSync(file),box]);
      const videoPath=await v.getAttribute("src");
      const replace=await admin.request.put(videoPath,{headers:{Origin:baseURL,"Content-Type":"video/mp4"},data});
      assert.equal(replace.status(),200);
      assert.equal((await replace.json()).videoSize,data.length);
      const end=await student.request.get(videoPath,{headers:{Range:"bytes=-8"}});
      assert.equal(end.status(),206);
      assert.equal((await end.body()).length,8);
      await student.reload();
      await student.waitForFunction(()=>document.querySelector("video")?.readyState >= 1);
      console.log("ok Next Route Handler upload and replacement",data.length,"bytes, suffix range and reload");
    }
    const url = await v.getAttribute("src");
    const range = await student.request.get(url, { headers: { Range: "bytes=0-9" } });
    assert.equal(range.status(), 206);
    assert.equal((await range.body()).length, 10);
    assert.match(range.headers()["content-range"], /^bytes 0-9\//);
    const position = student.waitForResponse(
      (r) => r.url().endsWith("/position") && r.request().method() === "PUT"
    );
    await v.evaluate(async (v) => {
      v.muted = true;
      await v.play();
      v.currentTime = 3.1;
      await new Promise((r) => setTimeout(r, 400));
      v.pause();
    });
    assert.equal((await position).status(), 200);
    console.log("ok protected 206 and position update");
    await student.goto("/my-courses");
    await student.getByRole("link", { name: /Continue · 00:03/ }).click();
    console.log("ok Continue link contains 00:03");
    await student.waitForFunction(() => document.querySelector("video")?.currentTime >= 3);
    await button(student, "Mark completed").click();
    await button(student, "Completed").waitFor();
    console.log(
      "ok enrollment required, second window counter, frontend Range, pause, resume, complete"
    );
    await student.goto("/courses/" + id);
    await student.getByText("100%").waitFor();
    await button(student, "Like · 0").click();
    await button(admin, "Like · 1").waitFor();
    await button(student, "Cancel enrollment").click();
    await admin.getByText("0 enrolled").waitFor();
    await admin.goto("/admin/courses");
    await button(row, "Delete " + title).click();
    await row.waitFor({ state: "detached" });
    console.log("ok live like + cancellation across windows, cascade cleanup");
  } catch (e) {
    console.error("FAIL", e.message, admin.url(), student.url());
    for (const [name, p] of [
      ["admin", admin],
      ["student", student],
    ]) {
      await p.screenshot({ path: join(process.env.SHOTS || ".", name + "-flow-error.png") });
    }
    process.exitCode = 1;
  } finally {
    await browser.close();
  }
})().catch((e) => {
  console.error(e);
  process.exitCode = 1;
});
