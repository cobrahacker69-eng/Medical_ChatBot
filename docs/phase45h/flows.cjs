// Run after browser.cjs against a fresh preview fixture with unused codes.
const {chromium}=require(process.env.PLAYWRIGHT_CORE);
const assert=require("node:assert/strict");
(async()=>{
 const browser=await chromium.launch();
 try {
  const base="http://127.0.0.1:5001";
  const p=await browser.newPage({viewport:{width:390,height:844},permissions:["geolocation"],
    geolocation:{latitude:12.9716,longitude:77.5946}});
  p.setDefaultTimeout(6000);
  await p.route(/^https:\/\//,r=>r.abort());
  const goto=path=>p.goto(base+path);
  const submit=s=>Promise.all([p.waitForNavigation(),p.locator(s).first().click()]);
  const email=()=>p.fill("#email","demo@example.org");
  const snap=name=>p.screenshot({path:__dirname+"/390-"+name+".png"});
  await goto("/emergency"); assert(await p.isVisible(".emergency-entry"));
  await goto("/notice"); await snap("notice");
  await goto("/verify"); await email(); await submit("form:has(#email) .primary");
  await p.fill("#code","123456"); await submit("form:has(#code) .primary");
  await p.waitForSelector("#message");
  await goto("/change-password"); await submit("form:has(input[value=send]) .primary");
  await p.waitForSelector("#code"); await snap("change-otp");
  await submit("form:has(input[value=cancel]) button");
  await goto("/care"); await p.selectOption("#kind","medical_clinic");
  await p.selectOption("#radius","25"); await p.click("#locate");
  await p.waitForSelector("#care-results article");
  assert.match(await p.innerText("#care-results"),/km straight line/);
  await p.locator("#care-results").evaluate(e=>e.scrollIntoView()); await snap("distance");
  await p.fill("#area","Unmapped example"); await p.click("#care-search .primary");
  await p.waitForFunction(()=>!document.querySelector("#locate").disabled);
  assert.equal(await p.locator("#care-results article").count(),0);
  await goto("/forgot"); await email(); await submit("form:has(#email) .primary");
  await p.waitForSelector("#code"); await snap("recovery"); await p.fill("#code","654321");
  await p.fill("#password","new synthetic test password"); await p.fill("#confirm","new synthetic test password");
  await submit("form:has(#code) .primary"); assert(p.url().endsWith("/recovered"));
  await snap("recovered");
  console.log("Passed public emergency, notice, verification, password challenge and cancel, device clinics, empty area and password recovery.");
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
