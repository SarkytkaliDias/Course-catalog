// Requires development + mock and a one-minute access-token lifetime.
// Set RESTART_SIGNAL only with a supervisor that restarts the isolated API process.
const {chromium}=require("playwright");
const {writeFileSync}=require("node:fs");
const assert=require("node:assert/strict");
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.CHROME_PATH||undefined,headless:true});
 const p=await browser.newPage({baseURL:process.env.WEB_URL||"http://localhost:3000"});
 const btn=name=>p.getByRole("button",{name,exact:true});
 p.setDefaultTimeout(18000);
 async function sign(){
  await p.getByLabel("Email address").fill("asel@example.com");
  await p.locator("input[name=password]").fill("nexus-local-class");
  await btn("Sign in").click();
 }
 try{
  await p.goto("/login?next=/assistant");
  await sign();
  await p.waitForURL(url=>url.pathname==="/assistant");
  const expiry=(await p.context().cookies()).find(c=>c.name==="session").expires;
  assert.ok(expiry-Date.now()/1000<65,"Start the API with ACCESS_TOKEN_MINUTES=1");
  await p.locator("input[name=text]").fill("Python and design");
  await btn("Recommend courses").click();
  await p.locator("a.result").first().waitFor();
  assert.equal(await p.locator("a.result").count(),3);
  await btn("Ask the catalog").click();
  await p.locator("input[name=text]").fill("PostgreSQL");
  await btn("Ask a question").click();
  await p.locator("a.result[href='/courses/databases-postgresql']").waitFor();
  await p.locator("input[name=text]").fill("arctic penguin migration");
  await btn("Ask a question").click();
  await p.getByText("There are no suitable courses in the catalog").waitFor();
  console.log("ok recommendation links, grounded question and empty answer");
  await p.goto("/courses/modern-frontend");
  await p.getByText("● online").waitFor();
  if(process.env.RESTART_SIGNAL){
    writeFileSync(process.env.RESTART_SIGNAL,"restart");
    await p.getByText("○ reconnecting…").waitFor();
    const outage=await browser.newPage({baseURL:process.env.WEB_URL||"http://localhost:3000"});
    await outage.goto("/courses");
    await outage.getByText("Connection interrupted").waitFor({timeout:12000});
    await p.getByText("● online").waitFor({timeout:35000});
    await outage.getByRole("button",{name:"Retry"}).click();
    await outage.getByRole("heading",{name:"Course catalog"}).waitFor({timeout:15000});
    console.log("ok API restart, visible retry and socket reconnection");
  }
  await p.waitForTimeout(Math.max(0,expiry*1000-Date.now()+2500));
  await p.goto("/account");
  await p.getByText("Session expired").waitFor();
  assert.equal(new URL(p.url()).searchParams.get("next"),"/account");
  await sign();
  await p.getByRole("heading",{name:"My account"}).waitFor();
  console.log("ok one-minute expiry and sign-in return");
 }finally{await browser.close()}
})().catch(e=>{console.error("FAIL",e.message);process.exitCode=1});
