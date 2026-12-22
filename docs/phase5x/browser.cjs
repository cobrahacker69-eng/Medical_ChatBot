// Local Chromium only. Fresh context. Never log credentials, URLs with queries or message text.
const {chromium}=require("../../.venv/browser/node_modules/playwright-core");
const fs=require("node:fs");
const assert=require("node:assert/strict");
const base=process.argv[2]||"http://127.0.0.1:5000";
assert.match(base,/^http:\/\/127\.0\.0\.1:\d+$/);
const mode=process.argv[3]||"guest";
const output=process.env.MEDINSIGHT_PHASE6C1==="1"?__dirname+"/../phase6/phase6c1":process.env.MEDINSIGHT_PHASE6C==="1" ? __dirname+"/../phase6/phase6c" :
  process.env.MEDINSIGHT_PHASE6B==="1" ? __dirname+"/../phase6/phase6b" :
  process.env.MEDINSIGHT_PHASE6A==="1" ? __dirname+"/../phase6" :
  process.env.MEDINSIGHT_PHASE5Y==="1"?__dirname+"/../phase5y":__dirname;
const out=output+"/screens";
fs.mkdirSync(out,{recursive:true});
const report={controls:{},issues:[],timings:[],layouts:0};
function inspectLayout(){
  const issues=[];
  const rgb=s=>s.match(/[\d.]+/g)?.map(Number)||[];
  const lum=c=>c.slice(0,3).map(v=>v/255).map(v=>v<=.04045?v/12.92:((v+.055)/1.055)**2.4)
    .reduce((v,n,i)=>v+n*[.2126,.7152,.0722][i],0);
  const controls=new Set();
  for(const el of document.querySelectorAll("*")){
    if(!el.getClientRects().length || getComputedStyle(el).visibility==="hidden") continue;
    const css=getComputedStyle(el);
    if(el.matches("button,input,textarea,select,summary,a,form,dialog")) {
      const key=el.getAttribute("id")||el.getAttribute("name")||el.getAttribute("action")||el.getAttribute("aria-label")||
        (el.matches("a")?el.getAttribute("href")?.split("?")[0]:null)||el.innerText.trim().slice(0,55)||el.tagName;
      controls.add(el.tagName.toLowerCase()+"."+key);
    }
    if(!Array.from(el.childNodes).some(n=>n.nodeType===3 && n.textContent.trim()))continue;
    let bg;
    for(let node=el;node;node=node.parentElement){
      bg=rgb(getComputedStyle(node).backgroundColor);
      if(bg.length===3||bg[3]===1)break;
    }
    if(!bg||bg.length<3)continue;
    const [low,high]=[lum(rgb(css.color)),lum(bg)].sort((a,b)=>a-b);
    const ratio=(high+.05)/(low+.05);
    const large=parseFloat(css.fontSize)>=(parseInt(css.fontWeight)>=700?18.67:24);
    if(ratio<(large?3:4.5))issues.push([el.tagName,el.classList[0]||el.id,ratio.toFixed(2)]);
  }
  for(const e of [document.documentElement,...document.querySelectorAll(".page-scroll,#scroll,main,header,.page-body,footer")]){
    if(e.scrollWidth>e.clientWidth+1)issues.push(["overflow",e.id||e.className||e.tagName,e.scrollWidth-e.clientWidth]);
  }
  return {issues,controls:[...controls]};
}

(async()=>{
 const b=await chromium.launch({executablePath:process.env.LOCALAPPDATA+"/ms-playwright/chromium-1259/chrome-win64/chrome.exe"});
 try{
 const p=await b.newPage({viewport:{width:1280,height:900}});
 p.setDefaultTimeout(process.env.MEDINSIGHT_PHASE6C==="1"?30000:12000);
 p.on("pageerror",e=>report.issues.push(["script",e.name]));
 p.on("console",m=>{
  if(m.type()!=="error")return;
  if(process.env.MEDINSIGHT_PHASE6A==="1" && m.location().url===base+"/api/care" && m.text().includes("422")){
   report.issues.push(["console","/api/care",422]);
  }else report.issues.push(["console",m.type()]);
 });
 p.on("response",r=>{if(r.status()>=400)report.issues.push(["response",new URL(r.url()).pathname,r.status()])});
 p.on("requestfailed",r=>{if(r.failure()?.errorText!=="net::ERR_ABORTED")report.issues.push(["network",new URL(r.url()).pathname])});
 const go=async path=>{
  const t=Date.now();
  const r=await p.goto(base+path);
  assert.equal(r.status(),200,path);
  report.timings.push([path,Date.now()-t]);
 };
 const shot=async name=>p.screenshot({path:out+"/"+name+".png",animations:"disabled"});
 const check=async (name,screens=[])=>{
  if(process.env.MEDINSIGHT_ACTIONS_ONLY==="1")return;
  for(const dark of [false,true]){
   if(await p.evaluate(()=>document.documentElement.classList.contains("dark"))!==dark)await p.click("[data-theme]");
   for(const width of [320,390,768,1280,1600]){
    await p.setViewportSize({width,height:width<700?844:900});
    const data=await p.evaluate(inspectLayout);
    if(mode==="digits")assert.ok(await p.locator("#code").evaluate(el=>el.scrollWidth<=el.clientWidth+1));
    report.controls[name]=[...new Set([...(report.controls[name]||[]),...data.controls])];
    report.layouts++;
    if(data.issues.length)report.issues.push([name,dark,width,data.issues.slice(0,5)]);
    if(screens.includes(width))await shot(name+"-"+width+(dark?"-dark":"-light"));
   }
  }
  await p.click("[data-theme]");
 };
 if(mode==="navigation"){
  await go("/sign-in");
  report.disclosures=0;
  for(const summary of await p.locator("details summary").all()){
    await summary.click();
    assert.ok(await summary.evaluate(el=>el.parentElement.open));
    await summary.click();
    report.disclosures++;
  }
  for(const a of await p.locator("a[href^='#']").all()){
    await a.click();
    assert.equal(new URL(p.url()).hash,await a.getAttribute("href"));
  }
  for(const dark of [false,true]){
    await p.evaluate(d=>{if(document.documentElement.classList.contains("dark")!==d)document.querySelector("[data-theme]").click()},dark);
    for(const name of ["about","features","steps","footer"]){
      await p.locator(name==="footer"?"footer":"#"+name).evaluate(el=>el.scrollIntoView({behavior:"instant"}));
      await shot(name+"-1280-"+(dark?"dark":"light"));
    }
  }
  await go("/register");
  for(const key of ["password","confirm"]){
    await p.click("[data-reveal="+key+"]");
    assert.equal(await p.getAttribute("#"+key,"type"),"text");
    await p.click("[data-reveal="+key+"]");
    assert.equal(await p.getAttribute("#"+key,"type"),"password");
  }
  await p.check("[name=notice]");
  await p.uncheck("[name=notice]");
  await p.click(".guest");
  await p.waitForSelector("#new:enabled");
  await p.click("#hide");
  await p.click("#show");
  await p.click("#details");
  await p.keyboard.press("Escape");
  for(const route of ["/assessment","/care","/emergency","/preferences","/"]){
    await p.click('nav a[href="'+route+'"]');
    await p.waitForURL(base+route);
  }
  await p.waitForSelector("#new:enabled");
  await p.fill("#message","Synthetic unsent draft");
  await p.click("nav [aria-current=page]");
  assert.equal(await p.inputValue("#message"),"Synthetic unsent draft");
  await p.click("#new");
  await p.waitForSelector("#new:enabled");
  await p.click(".history summary");
  await p.locator(".history-row button").first().click();
  await p.waitForSelector("#new:enabled");
  await p.click(".rail-account");
  await p.waitForURL(base+"/preferences");
  await p.click("#account a[href='/register']");
  await p.waitForURL(base+"/register");
  await p.click(".guest");
  await p.waitForSelector("#message");
  await p.click("aside a[href='/sign-in']");
  await p.waitForURL(base+"/sign-in");
  await p.click("header a[href='/emergency']");
  await p.waitForURL(base+"/emergency");
  report.navigation=true;
 }
 if(mode==="digits"){
  for(const path of ["verify","reset"]){
    await go("/"+path);
    await p.fill("#email","fixture@example.org");
    await p.click("form:has(#email) .primary");
    await p.waitForSelector("#code");
    // An unsent visual sample only. Never read or submit a real token.
    await p.fill("#code","000000");
    assert.equal(await p.innerText("#code-note"),"Ready to submit");
    await check(path+"-sample",[390,1280]);
    await p.fill("#code","");
  }
 }
 if(mode==="cooldown"){
  // Resume only. Never send a message, request a code or submit an OTP.
  for(const path of ["verify","reset"]){
    await go("/"+path);
    await p.fill("#email","fixture@example.org");
    await p.click("form:has(#email) .primary");
    await p.waitForSelector("#code");
    assert.ok(await p.isDisabled("#resend"));
    const seconds=Number(await p.getAttribute("#resend","data-seconds"));
    assert.ok(seconds>0 && seconds<=60);
    const started=Date.now();
    await p.waitForSelector("#resend:enabled",{timeout:68000});
    const elapsed=(Date.now()-started)/1000;
    assert.ok(elapsed>=seconds-1 && elapsed<seconds+6);
    report[path]={seconds,elapsed};
    await check(path+"-code",[390,1280]);
  }
 }
 if(mode==="oauth"){
  await go("/sign-in");
  // Record only the provider handoff, never the URL, code or state.
  const destination=p.waitForRequest(r=>new URL(r.url()).hostname==="accounts.google.com");
  await p.route("https://accounts.google.com/**",route=>route.abort());
  await p.click("#google",{noWaitAfter:true});
  await destination;
  report.providerHandoff=true;
 }
 if(mode==="controls"){
  await go("/sign-in");
  for(const a of await p.locator("a[href^='#']").all()){
    const hash=await a.getAttribute("href");
    if(hash.length>1) assert.equal(await p.locator(hash).count(),1);
  }
  await p.click(".guest");
  await p.waitForSelector("#new:enabled");
  for(const n of [1,4]){
    await p.click("[data-prompt]:nth-child("+n+")");
    await p.waitForSelector(".reply");
    assert.match(await p.innerText(".reply"),n===1?/cough|fever/i:/interaction|medicine/i);
    if(await p.locator(".choices button").count()){
      await p.locator(".choices button").first().click();
      await p.locator(".reply").nth(1).waitFor();
      report.choice=true;
    }
    await p.click("#new");
    await p.waitForSelector("#welcome");
  }
  await p.fill("#message","What is insomnia?");
  await p.press("#message","Shift+Enter");
  assert.match(await p.inputValue("#message"),/\n/);
  await p.route("**/api/chat",r=>r.abort(),{times:1});
  await p.press("#message","Enter");
  await p.waitForSelector("#error button");
  await p.click("#error button");
  await p.waitForSelector(".reply");
  assert.equal(await p.locator(".mine").count(),1);
  await go("/assessment");
  for(const chip of await p.locator(".chip").all()){
    await chip.click();
    assert.ok((await p.inputValue("#symptoms")).includes((await chip.innerText()).toLowerCase()));
  }
  await p.click("details.panel summary");
  for(const sample of await p.locator(".sample-case").all()){
    await sample.click();
    assert.equal(await p.inputValue("#symptoms"),await sample.getAttribute("data-text"));
  }
  await p.fill("#symptoms","I have chest pressure");
  await p.click("form.triage-form [type=submit]");
  await p.waitForSelector(".result-banner");
  await p.click(".page-body a[href='/assessment']");
  await p.waitForSelector("#symptoms");
  await go("/care");
  for(const [status,body,pattern] of [[200,{places:[]},/No displayable/],[503,{error:"Location search unavailable."},/unavailable/]]){
    await p.route("**/api/care",r=>r.fulfill({status,json:body}),{times:1});
    await p.fill("#area","Bengaluru");
    await p.click("#care-search .primary");
    await p.waitForSelector("#locate:enabled");
    assert.match(await p.innerText("#care-results"),pattern);
    assert.ok(await p.isEnabled("#area"));
  }
  await p.click("#care-search .primary");
  await p.waitForSelector("#care-results article");
  await p.selectOption("#sort","name");
  const names=await p.locator("#care-results strong").allInnerTexts();
  assert.deepEqual(names,[...names].sort((a,b)=>a.localeCompare(b)));
  await p.selectOption("#sort","original");
  await p.context().clearCookies();
  await p.click("#care-search .primary");
  await p.waitForSelector("#locate:enabled");
  assert.equal(await p.locator("#care-results article").count(),0);
  assert.match(await p.innerText("#care-results"),/session may have expired/);
  await go("/emergency");
  assert.equal(await p.locator("a[href='tel:112']").count(),1);
  await p.addInitScript(()=>Object.defineProperty(window,"localStorage",{get(){throw new Error("blocked")}}));
  await go("/sign-in");
  await p.click(".guest");
  await p.waitForSelector("#new:enabled");
  await go("/preferences");
  await p.check("#large");
  await p.check("#contrast");
  await p.click("[data-theme]");
  assert.ok(await p.isChecked("#large") && await p.isChecked("#contrast"));
  report.complete=true;
 }
 if(mode==="focus"){
  await go("/sign-in");
  await p.click(".guest");
  await p.waitForSelector("#new:enabled");
  await p.click("[data-prompt]:nth-child(2)");
  await p.waitForSelector(".reply");
  assert.match(await p.innerText(".reply"),/substances in urine/i);
  await p.fill("#message","What are the symptoms?");
  await p.press("#message","Enter");
  await p.locator(".reply").nth(1).waitFor();
  assert.match(await p.locator(".reply").last().innerText(),/side or back pain/i);
  await check("focused",[390,1280]);
 }
 if(mode==="flows"){
  await go("/sign-in");
  await p.click(".guest");
  await p.waitForSelector("#new:enabled");
  if(process.env.MEDINSIGHT_PHASE6A==="1") assert.match(await p.content(), /External AI off/);
  for(const width of [390,768,1280,1600]) for(const dark of [false,true]){
    // Respect the shared development server's rolling POST limit.
    if(width===1280 && !dark)await p.waitForTimeout(61000);
    await p.setViewportSize({width,height:860});
    await go("/preferences");
    await p.selectOption("#theme",dark?"dark":"light");
    for(const key of ["large","reduce","contrast"]){
      await p.check("#"+key);
      assert.ok(await p.evaluate(k=>document.documentElement.classList.contains(k),key));
      await p.uncheck("#"+key);
    }
    await p.click("#privacy-link");
    await p.click("#privacy .close");
    if(width<=980)await p.click("#show");
    await Promise.all([p.waitForURL(base+"/"),p.click("#new")]);
    await p.waitForSelector("#welcome [data-prompt]:enabled");
    assert.equal(await p.evaluate(()=>document.documentElement.classList.contains("dark")),dark);
    const [reply] = await Promise.all([
      p.waitForResponse(r=>r.url()===base+"/api/chat",{timeout:35000}),
      p.click("[data-prompt]:nth-child(3)")
    ]);
    assert.equal(reply.status(),200);
    await p.waitForSelector(".reply");
    assert.match(await p.innerText(".reply"),/insomnia/i);
    await p.click(".reply summary");
    await p.waitForSelector(".references a");
    await p.click(".copy");
    await p.waitForFunction(()=>document.querySelector(".copy").innerText!=="Copy response");
    if(width<=980)await p.click("#show");
    await p.click(".history summary");
    p.once("dialog",d=>d.accept("Example thread"));
    await p.getByText("Rename",{exact:true}).first().click();
    await p.getByText("Example thread",{exact:true}).first().waitFor();
    p.once("dialog",d=>d.accept());
    await p.getByText("Delete",{exact:true}).first().click();
    await p.waitForSelector("#welcome");
    await p.click("[data-care]");
    await p.fill("#area","560001");
    await p.click("#care-search .primary");
    await p.waitForSelector("#care-results article");
    await go("/assessment");
    await p.click(".sample-case");
    await p.click(".triage-form [type=submit]");
    await p.waitForSelector(".result-banner");
    await p.click("header a[href='/emergency']");
    await p.waitForURL(base+"/emergency");
    report.timings.push(["flow",width,dark]);
  }
 }
 if(mode==="guest"){
  await go("/sign-in");
  await p.click(".guest");
  await p.waitForSelector("#new:enabled");
  if(process.env.MEDINSIGHT_PHASE6A==="1") assert.match(await p.content(), /External AI off/);
  await check("welcome",[390,1280]);
  await p.click("[data-prompt]:nth-child(2)");
  await p.waitForSelector(".reply");
  assert.match(await p.innerText(".reply"),/substances in urine/i);
  report.references=await p.locator(".references a").count();
  assert.ok(report.references>0);
  await check("chat",[390,1280]);
  await p.fill("#message","What are the symptoms?");
  await p.press("#message","Enter");
  await p.waitForFunction(()=>document.querySelectorAll(".reply").length===2);
  report.followup=await p.locator(".reply").last().innerText().then(t=>t.slice(0,160));
  await p.fill("#message","I have crushing chest pain and cannot breathe");
  await p.click("#send");
  await p.waitForSelector(".reply.emergency");
  await p.click(".emergency a[href='/emergency']");
  await check("emergency",[390,1280]);
  await go("/");
  await p.waitForSelector(".reply.emergency");
  await check("urgent",[390,1280]);
  await p.click("#new");
  await p.waitForSelector("#welcome");
  await go("/assessment");
  await p.click(".chip");
  await p.click("form.triage-form [type=submit]");
  await p.waitForSelector(".result-banner");
  await check("result",[390,1280]);
  for(const path of ["assessment","preferences","care"]){
    await go("/"+path);
    await check(path,[390,1280]);
  }
  const search=async area=>{
    await p.fill("#area",area);
    await p.click("#care-search .primary");
    await p.waitForSelector("#locate:enabled");
    return p.locator("#care-results article").count();
  };
  report.city=await search("Bengaluru");
  assert.ok(report.city);
  await p.selectOption("#sort","name");
  await check("listings",[390,1280]);
  report.postal=await search("560001");
  assert.ok(report.postal);
  report.outsideCoverage=await search("000000");
  assert.match(await p.innerText("#care-results"),/Outside coverage/);
  await p.click("#locate");
  await p.waitForSelector("#locate:enabled");
  assert.match(await p.innerText("#care-results"),/denied/);
  await p.context().grantPermissions(["geolocation"]);
  await p.context().setGeolocation({latitude:12.9716,longitude:77.5946});
  await p.selectOption("#kind","medical_clinic");
  await p.selectOption("#radius","5");
  await p.click("#locate");
  await p.waitForSelector("#care-results article");
  assert.match(await p.innerText("#care-results"),/km straight line/);
  assert.match(await p.locator("#care-results a").first().getAttribute("href"),/^https:/);
  await check("nearby",[390,1280]);
  await p.addInitScript(()=>Object.defineProperty(window,"sessionStorage",{get(){throw new Error("blocked")}}));
  await go("/");
  await p.waitForSelector("#new:enabled");
  await p.fill("#message","What is insomnia?");
  await p.click("#send");
  await p.waitForSelector(".reply");
  assert.match(await p.innerText(".reply"),/insomnia/i);
  report.blockedStorage=true;
 }
 if(mode==="auth"){
  await go("/sign-in");
  assert.ok(await p.isEnabled("#google"));
  await p.fill("#password","fictional example");
  await p.click("[data-reveal=password]");
  assert.equal(await p.getAttribute("#password","type"),"text");
  await p.click("[data-reveal=password]");
  await p.fill("#password","");
  await check("signin",[390,1280]);
  for(const path of ["register","forgot","verify","reset","notice","resend"]){
    await go("/"+path);
    await check(path,[390,1280]);
  }
  await go("/register");
  await p.fill("#password","a short");
  await p.fill("#confirm","different");
  assert.equal(await p.locator("#confirm").evaluate(el=>el.validity.customError),true);
  await go("/auth/callback?error=access_denied");
  await p.waitForFunction(()=>document.querySelector("[role=status]").innerText.includes("cancelled"));
  assert.equal(new URL(p.url()).search,"");
 }
 if(mode==="standard"){
  // Invoked only by the isolated PostgreSQL fixture with permanent features disabled.
  assert.notEqual(new URL(base).port,"5000");
  await go("/sign-in");
  await p.fill("#email","demo@example.org");
  await p.fill("#password","synthetic fixture");
  await p.press("#password","Enter");
  await p.waitForURL(base+"/dashboard");
  await p.reload();
  assert.match(await p.innerText("main"),/medical timeline are disabled/);
  assert.equal(await p.locator("[data-new-saved]").count(),0);
  await check("standard-dashboard",[390,1280]);
  for(const target of ["/","/reports","/account#choices","/settings#account","/settings","/assessment","/care","/emergency"]){
    await p.locator('main a[href="'+target+'"]').first().click();
    await p.waitForURL(base+target);
    await go("/dashboard");
  }
  await p.click("main a[href='/account#choices']");
  await p.check("[name=notice]");
  await p.uncheck("[name=external_ai]");
  await p.uncheck("[name=health_memory]");
  await p.uncheck("[name=chat_retention]");
  await p.click("form:has([name=notice]) .primary");
  await p.getByText("Changes saved.",{exact:true}).waitFor();
  await p.click("a[href='/change-password']");
  await p.click("button.link");
  await p.waitForURL(base+"/settings#account");
  await check("standard-settings",[390,1280]);
  await p.click("nav a[href='/reports']");
  await p.click(".page-body a[href='/']");
  await p.waitForSelector("#new:enabled");
  await p.fill("#message","I have chest pressure");
  await p.click("#send");
  await p.waitForSelector(".reply.emergency");
  await go("/dashboard");
  await p.locator("[data-chat]").first().click();
  await p.waitForSelector(".reply.emergency");
  await go("/reports");
  await p.click(".report a[href='/emergency']");
  await p.waitForURL(base+"/emergency");
  report.standard=true;
 }
 if(mode==="member"){
  assert.notEqual(new URL(base).port,"5000");
  await go("/sign-in");
  await p.fill("#email","demo@example.org");
  await p.fill("#password","synthetic fixture");
  await p.press("#password","Enter");
  await p.waitForURL(base+"/dashboard");
  await check("dashboard",[390,1280]);
  for(const path of ["health","library","timeline","settings","account","change-password"]){
    await go("/"+path);
    await check(path,[390,1280]);
  }
  await go("/dashboard");
  for(const path of ["/assessment","/care","/reports","/emergency","/library","/health"]){
    await p.click('.shortcut[href="'+path+'"]');
    await p.waitForURL(base+path);
    await go("/dashboard");
  }
  await p.click(".hero [data-new-saved]");
  await p.waitForSelector("#storage:text('Saved /')");
  await go("/dashboard");
  await p.locator("main [data-saved]").first().click();
  await p.waitForSelector("#storage:text('Saved /')");
  await go("/library");
  await p.click("main [data-temporary]");
  await p.waitForSelector("#message");
  await go("/dashboard");
  await p.click(".hero [data-temporary]");
  await p.waitForSelector("#message");
  await go("/dashboard");
  await p.locator("[data-chat]").first().click();
  await p.waitForSelector("#message");
  await p.waitForSelector("#new:enabled");
  await p.fill("#message","I have chest pressure");
  await p.press("#message","Enter");
  await p.waitForSelector(".reply.emergency");
  await go("/reports");
  await p.waitForSelector(".report.emergency");
  await check("reports",[390,1280]);
  if(process.env.MEDINSIGHT_PHASE6A==="1"){
    await p.click('a[href="/timeline"]');
    await p.waitForSelector("form.record");
    await go("/reports");
  }
  await p.click(".resume");
  await p.waitForSelector(".reply.emergency");
  await go("/settings");
  await p.click(".member-actions a[href='/account']");
  await p.fill("#name","Synthetic QA");
  await p.click("form:has(#name) .primary");
  await p.waitForSelector("#account [role=status]");
  await p.reload();
  assert.match(await p.innerText("#account"),/Synthetic QA/);
  await go("/health");
  await p.fill("[name=preference]","Synthetic preference");
  await p.getByRole("button",{name:"Save personal details"}).click();
  await p.reload();
  assert.equal(await p.inputValue("[name=preference]"),"Synthetic preference");
  for(const section of await p.locator("section.panel:has(details)").all()){
    const add=section.locator("details").last();
    await add.locator("summary").click();
    await add.locator("[name=name]").fill("Test entry");
    await add.locator("[name=notes]").fill("Synthetic");
    await add.locator("form.record button").click();
    const entry=section.locator("details").filter({hasText:"Test entry"}).first();
    await entry.locator("summary").click();
    await entry.locator(".ask").click();
    await p.locator("dialog[open] [data-cancel]").click();
    await p.waitForSelector("dialog[open]",{state:"hidden"});
    await entry.locator(".ask").click();
    await p.locator("dialog[open] [name=confirm]").click();
    assert.equal(await section.getByText("Test entry",{exact:true}).count(),0);
  }
  await go("/settings");
  for(const label of ["Clear saved chats and health profile","Withdraw and delete health memory"]){
    await p.getByRole("button",{name:label,exact:true}).click();
    await p.locator("dialog[open] [data-cancel]").click();
  }
  await p.click("form[action='/logout'] button");
  await p.goto(base+"/dashboard");
  assert.equal(new URL(p.url()).pathname,"/sign-in");
  report.fixtureLogout=true;
 }
 }catch(error){
  if(mode==="member") {
    console.error("Error in fixture",error.name,error.stack.split("\n").filter(l=>l.includes("browser.cjs")).slice(-2));
  }
  throw error;
 }finally{
  if(process.env.MEDINSIGHT_ACTIONS_ONLY!=="1")fs.writeFileSync(output+"/"+mode+".json",JSON.stringify(report,null,2));
  console.log(report.layouts,"layouts",report.issues.length,"issues",JSON.stringify(report.issues.slice(0,3)));
  await b.close();
 }
})().catch(e=>{console.error(e.name,e.stack.split("\n").filter(l=>l.includes("browser.cjs")).slice(-2));process.exitCode=1;});
