const {chromium}=require(process.env.PLAYWRIGHT_CORE);
const assert=require("node:assert/strict"), fs=require("node:fs");
(async()=>{
 const browser=await chromium.launch();
 const stats=[], errors=[];
 try {
 for(const width of [1280,390,320,768,1600]){
  const context=await browser.newContext({viewport:{width,height:width<500?844:900},reducedMotion:"reduce"});
  const p=await context.newPage();
  p.setDefaultTimeout(20000);
  p.on("pageerror",e=>errors.push(e.message));
  let base="http://127.0.0.1:5001";
  await p.route(/^https:\/\//,route=>route.abort());
  const goto=async path=>{console.log(width,path);const r=await p.goto(base+path); assert.equal(r.status(),200,path)};
  const click=s=>p.locator(s).first().click(), fill=(s,v)=>p.fill(s,v);
  const submit=async s=>Promise.all([p.waitForNavigation(),click(s)]);
  const snap=async name=>{
    const data=await p.evaluate(()=>({
      overflow:[document.documentElement,...document.querySelectorAll(".page-scroll,#scroll,main,footer,.card")].filter(e=>e.scrollWidth>e.clientWidth+1).map(e=>e.className||e.id||e.tagName+' '+e.className),
      dom:Math.round(performance.getEntriesByType("navigation")[0].domContentLoadedEventEnd)
    }));
    const labels=await p.evaluate(()=>[...document.querySelectorAll("button,input,textarea,select,a[href]")].filter(e=>e.checkVisibility() && !e.closest('details:not([open])') && !(e.innerText?.trim() || e.labels?.length || e.getAttribute("aria-label") || e.getAttribute("aria-labelledby") || e.title)).map(e=>e.id||e.tagName));
    stats.push({width,name,...data,labels});
    if(data.overflow.length) console.log("overflow",width,name,data.overflow);
    if([1280,390].includes(width)) await p.screenshot({path:__dirname+"/"+width+"-"+name+".png",fullPage:["register","profile"].includes(name)});
  };
  const email="demo@example.org", pass="four synthetic words only";
  await goto("/sign-in"); await snap("sign-in");
  await goto("/forgot"); await snap("forgot");
  await goto("/register"); await snap("register");
  await click("form[action='/register'] .primary");
  assert(await p.locator("#name:invalid").count());
  await fill("#name","Demo"); await fill("#email",email); await fill("#password",pass); await fill("#confirm",pass);
  await p.check("[name=notice]"); await submit("form[action='/register'] .primary");
  await p.waitForSelector("#code"); await snap("otp");
  assert(await p.isDisabled("#resend"));
  await goto("/sign-in"); await fill("#email",email); await fill("#password",pass);
  await click("[data-reveal]"); assert.equal(await p.getAttribute("#password","type"),"text");
  await submit("form[action='/sign-in'] .primary");
  await p.waitForSelector("#message"); await snap("chat");
  async function ask(v){
   const n=await p.locator(".reply").count();
   await fill("#message",v); await p.press("#message","Enter");
   await p.locator(".reply").nth(n).waitFor();
  }
  await ask("My ear hurts");
  assert.match(await p.locator(".reply").last().innerText(),/unavailable/);
  await snap("unavailable");
  await click(".evidence summary"); await snap("structured");
  await p.check("#skip-groq");
  await click(".choices button"); await p.locator(".reply").nth(1).waitFor();
  await p.locator(".reply").last().evaluate(e=>e.scrollIntoView({block:"end"}));
  await snap("multi");
  await p.reload(); await p.locator(".reply").nth(1).waitFor();
  assert(await p.isChecked("#skip-groq"));
  await ask("I also have a cough");
  await goto("/reports"); await snap("reports");
  await goto("/dashboard"); await snap("dashboard");
  await submit("[data-chat]"); await p.locator(".reply").nth(2).waitFor();
  await ask("I cannot breathe"); await p.waitForSelector(".emergency .action"); await snap("escalation");
  await goto("/reports"); await p.waitForSelector(".report.emergency");
  await snap("emergency-report");
  const second=await p.context().newPage();
  await second.goto(base+"/"); await second.waitForSelector(".reply.emergency");
  await second.close();
  await goto("/settings"); await snap("settings");
  await click("#large"); await click("#contrast"); await p.reload(); assert(await p.isChecked("#large"));
  await click("#large"); await click("#contrast");
  await click("#privacy-link"); await snap("data-use"); await p.keyboard.press("Escape");
  await goto("/change-password"); await snap("change-password");
  await goto("/account"); await snap("profile");
  await p.goto(base+"/account#choices"); await snap("privacy");
  await goto("/emergency"); await snap("emergency"); assert.equal(await p.getAttribute(".danger","href"),"tel:112");
  if(width<981){await click("#show"); await snap("navigation"); await p.keyboard.press("Escape"); assert(await p.isHidden("#rail"))}
  else {await click("#hide"); await click("#show")}
  await goto("/assessment"); await snap("assessment");
  await click(".chip"); assert(await p.inputValue("#symptoms"));
  await click(".sample-case"); await submit(".triage-form [type=submit]"); await snap("result");
  await goto("/care"); await snap("care");
  await click("#locate"); await p.getByText(/Location unavailable or denied/).waitFor();
  await fill("#area","Bengaluru"); await click("#care-search .primary"); await p.waitForSelector("#care-results article");
  await p.selectOption("#sort","name"); await p.locator("#care-results").evaluate(e=>e.scrollIntoView()); await snap("results");
  if(width===1280){
   await goto("/account");
   await fill("#name","Test visitor"); await submit("form:has(#name) .primary");
   await p.getByText("Profile saved.").waitFor();
   await goto("/account"); await fill("#name","Demo"); await submit("form:has(#name) .primary");
   await goto("/account"); await p.uncheck("[name=external_ai]");
   await submit("form:has([name=external_ai]) .primary");
   assert(!await p.isChecked("[name=external_ai]"));
   await p.check("[name=notice]"); await p.check("[name=external_ai]");
   await submit("form:has([name=external_ai]) .primary");
   await goto("/"); await submit("#new"); await click("[data-prompt]");
   await p.waitForSelector(".reply"); await click(".copy");
   await click(".history summary");
   p.once("dialog",d=>d.accept("Test thread")); await click(".history-row button:nth-child(2)");
   await p.getByText("Test thread").waitFor();
   p.once("dialog",d=>d.accept()); await submit(".history-row button:nth-child(3)");
  }
  await goto("/settings"); await submit("form[action='/logout'] button");
  await goto("/reports"); assert(p.url().endsWith("/sign-in"));
  if(width===1280) {
   base="http://127.0.0.1:5000"; await goto("/"); await snap("guest-entry"); await submit("button.guest");
   await p.route("**/api/chat",async r=>{assert.equal((await r.fetch()).status(),200); await r.abort()},{times:1});
   await fill("#message","What is dengue?"); await p.press("#message","Enter"); await click("#error button");
   await p.waitForSelector(".reply"); await p.reload(); await p.waitForSelector(".reply");
   assert.equal(await p.locator(".mine").count(),1);
   await click(".evidence summary"); await p.waitForSelector(".references a"); await snap("references");
  }
  await context.close();
 }
 assert.deepEqual(errors,[]);
 assert.deepEqual(stats.filter(row=>row.overflow.length),[]);
 }finally{
  fs.writeFileSync(__dirname+"/browser.json",JSON.stringify({stats,errors},null,2));
  await browser.close();
 }
})().catch(e=>{console.error(e);process.exitCode=1});
