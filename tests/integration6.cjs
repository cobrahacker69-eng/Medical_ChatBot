const {chromium}=require("../.venv/browser/node_modules/playwright-core");
const assert=require("node:assert/strict"),fs=require("node:fs");
const [port,phase]=process.argv.slice(2);
assert.ok(/^\d+$/.test(port)&&port!=="5000"&&["before","after","final"].includes(phase));
const base="http://127.0.0.1:"+port,out="docs/phase6-final/"+phase;
const auditSource=fs.readFileSync("docs/phase5x/browser.cjs","utf8");
const inspectLayout=require("node:vm").runInNewContext("("+auditSource.slice(auditSource.indexOf("function inspectLayout"),auditSource.indexOf("(async()=>"))+")");
fs.mkdirSync(out,{recursive:true});
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.LOCALAPPDATA+"/ms-playwright/chromium-1259/chrome-win64/chrome.exe"});
 try{
 const p=await browser.newPage();
 p.setDefaultTimeout(20000);
 const log={pages:{},errors:[],layouts:0,overflow:[],changes:[]};
 log.consoleErrors=[];
 p.on("console",msg=>{
   if(msg.type()==="error")log.consoleErrors.push([new URL(p.url()).pathname,msg.text().match(/status of (\d+)/)?.[1]||"other"]);
 });
 p.on("pageerror",e=>log.errors.push(e.name));
 await p.route("**/*",r=>r.request().url().startsWith(base+"/")?r.continue():r.abort());
 if(phase!=="after")await p.addInitScript(()=>{
   window.shifts=0;
   new PerformanceObserver(list=>{
     for(const entry of list.getEntries())if(!entry.hadRecentInput)window.shifts+=entry.value;
   }).observe({type:"layout-shift",buffered:true});
   document.addEventListener("DOMContentLoaded",()=>{
     window.initialDark=document.documentElement.classList.contains("dark");
   });
 });
 async function audit(route,name){
   await p.goto(base+route);
   const capture=true;
   log.pages[name]=await p.evaluate(()=>({route:location.pathname,load:Math.round(performance.now()),nodes:document.querySelectorAll("*").length,controls:[...document.querySelectorAll("button,input,select,a,summary")].map(e=>e.getAttribute("aria-label")||e.id||e.name||e.tagName)}));
   for(const width of [320,375,390,768,1024,1280,1440,1920]){
     await p.setViewportSize({width,height:900});
     for(const dark of [false,true]){
       const result=await p.evaluate(d=>{
         const root=document.documentElement,t=performance.now();
         if(root.classList.contains("dark")!==d)document.querySelector("[data-theme]").click();
         const overflow=root.scrollWidth>innerWidth+1;
         return [root.classList.contains("dark"),performance.now()-t,overflow];
       },dark);
       log.layouts++;log.changes.push(result[1]);
       assert.equal(result[0],dark);
       if(result[2])log.overflow.push([name,width,dark]);
       if(phase!=="after"){
         const {issues}=await p.evaluate(inspectLayout);
         if(issues.length)(log.warnings??=[]).push([name,width,dark,issues]);
       }
       if(capture&&(width===390||width===1280))await p.screenshot({path:out+"/"+name+width+(dark?"-dark":"-light")+".png",animations:"disabled"});
       if(name==="chat"&&width===390&&dark){
         await p.click("#show");await p.screenshot({path:out+"/drawer.png",animations:"disabled"});await p.click("#hide");
       }
     }
   }
   await p.reload();assert.ok(await p.locator("html.dark").count());
   if(phase!=="after"){
     log.pages[name].resources=await p.evaluate(()=>({
       heap:performance.memory.usedJSHeapSize,requests:performance.getEntriesByType("resource").length,bytes:performance.getEntriesByType("resource").reduce((sum,r)=>sum+r.encodedBodySize,0),
       shiftAtLoad:window.shifts
     }));
     assert.ok(await p.evaluate(()=>window.initialDark));
     const checks=await p.evaluate(async()=>{
       const root=document.documentElement,button=document.querySelector("[data-theme]");
       const colors=[];
       for(let n=0;n<4;n++){
         button.click();
         const color=()=>getComputedStyle(document.body).backgroundColor;
         const value=color();
         if(root.classList.contains("dark")!==Boolean(n%2))return false;
         for(let i=0;i<2;i++){
           await new Promise(requestAnimationFrame);
           if(color()!==value)return false;
         }
         colors.push(value);
       }
       return new Set(colors).size===2&&colors[0]===colors[2]&&colors[1]===colors[3];
     });
     assert.ok(checks);
     log.frameChecks=(log.frameChecks||0)+4;
   }
   console.log(name,log.pages[name].route);
 }
 for(const path of ["register","forgot","verify","reset","sign-in"])await audit("/"+path,path);
 if(phase==="final"){
   // Isolated UI contract only. No real auth code, provider or authenticated session.
   const cb=await browser.newPage();
   const phases=[];
   let posts=0;
   await cb.exposeFunction("phaseSeen",phase=>phases.push(phase));
   await cb.addInitScript(()=>{
     sessionStorage.setItem("medinsight-oauth","fixture");
     new MutationObserver(records=>{
       for(const rec of records)window.phaseSeen(rec.target.dataset.authPhase);
     }).observe(document,{subtree:true,attributes:true,attributeFilter:["data-auth-phase"]});
   });
   await cb.route("**/*",r=>{
     const req=r.request(),u=new URL(req.url());
     if(u.origin!==base)return r.abort();
     if(u.pathname==="/auth/return-token")return r.fulfill({json:{csrf:"fixture"}});
     if(req.method()==="POST"&&u.pathname==="/auth/callback"){
       posts++;
       assert.equal(req.headers()["x-csrf-token"],"fixture");
       assert.equal(req.postData(),"state=fixture&code=fixture");
       return r.fulfill({json:{authenticated:true}});
     }
     if(u.pathname==="/dashboard")return r.fulfill({contentType:"text/html",body:"<p>Navigation observed</p>"});
     return req.method()==="GET"?r.continue():r.abort();
   });
   await cb.goto(base+"/auth/callback?code=fixture",{waitUntil:"commit"});
   await cb.waitForURL(base+"/dashboard");
   assert.equal(posts,1);
   assert.ok(phases.includes("verify")&&phases.includes("success"));
   log.syntheticCallback={phases,posts};
   await cb.close();
   for(const name of ["notice","resend","recovered","auth/callback","missing-test-page"]){
     const res=await p.goto(base+"/"+name);
     if(name==="missing-test-page")assert.equal(res.status(),404);
     for(const width of [320,1280]){
       await p.setViewportSize({width,height:820});
       for(const dark of [false,true]){
         await p.emulateMedia({colorScheme:dark?"dark":"light"});
         if(Boolean(await p.locator("html.dark").count())!==dark){
           if(await p.locator("[data-theme]").count())await p.click("[data-theme]");
           else await p.evaluate(d=>document.documentElement.classList.toggle("dark",d),dark);
         }
         assert.ok(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1));
       }
     }
     (log.extra??=[]).push([name,res.status(),new URL(p.url()).pathname]);
     await p.screenshot({path:out+"/"+name.replace("/","-")+".png"});
   }
   await p.emulateMedia({colorScheme:"light"});
   await p.goto(base+"/sign-in");
 }
 await p.fill("#email","a@example.org");await p.fill("#password","synthetic fixture");await p.press("#password","Enter");await p.waitForURL(base+"/dashboard");
 for(const path of ["dashboard","reports","care","assessment","emergency","settings","account","change-password","chat"])await audit(path==="chat"?"/":"/"+path,path);
 if(phase!=="before"){
   await p.keyboard.press("Control+k");
   await p.fill("#page-query","no-such-page");
   assert.equal(await p.locator("#destinations a").count(),0);
   await p.fill("#page-query","hospital");
   await p.press("#page-query","ArrowDown");
   assert.ok(await p.locator("#destinations a:focus").count());
   await p.keyboard.press("Enter");
   await p.waitForURL(base+"/care");
   if(phase==="final"){
     await p.click(".facility-tabs button:last-child");
     assert.equal(await p.inputValue("#kind"),"medical_clinic");
     await p.click(".facility-tabs button:first-child");
   }
   await p.fill("#area","Bengaluru");
   await p.click("#care-search button.primary");
   await p.waitForSelector("#care-results article");
   if(phase==="final"){
     await p.click(".pick-place");
     assert.equal(await p.locator(".pick-place[aria-pressed=true]").count(),1);
     if(await p.locator(".geo").count()){
       await p.click(".geo summary");
       await p.click(".geo-plot button:last-child");
       await p.locator(".geo").screenshot({path:out+"/locations.png"});
     }
   }
   const first=await p.locator("#care-results strong").first().innerText();
   await p.fill("#facility-query","no-such-facility");
   assert.equal(await p.locator("#care-results article").count(),0);
   await p.fill("#facility-query",first);
   assert.ok(await p.locator("#care-results article").count());
   if(phase==="final"){
     await p.goto(base+"/assessment");
     await p.fill("#chip-search","head");
     await p.click(".chip:visible");
     await p.click(".context-tools summary");
     await p.click(".context-tools .chip");
     await p.click("#read-back");
     assert.equal(await p.innerText("#read-panel p"),"headache, mild");
     await p.click("#read-panel button");
     await p.click(".triage-form [type=submit]");
     await p.waitForSelector(".result-banner");
     await p.screenshot({path:out+"/results.png"});
     await p.goto(base+"/settings");
     for(const href of ["appearance","manage","data","account"])await p.click('.settings-nav a[href="#'+href+'"]');
   }
   await p.goto(base+"/dashboard");
   await p.click("#search-top");
   await p.fill("#page-query","care");
   await p.waitForSelector("#destinations mark");
   await p.keyboard.press("Escape");
   assert.ok(await p.locator("#search-top:focus").count());
   const cdp=await p.context().newCDPSession(p);
   await cdp.send("Performance.enable");
   const duration=async()=>(await cdp.send("Performance.getMetrics")).metrics.find(m=>m.name==="TaskDuration").value;
   const start=await duration();
   await p.hover(".records");
   await p.waitForSelector(".records.lit");
   await p.hover(".ask-now");
   await p.waitForSelector(".ask-now.lit");
   log.hoverTaskMs=Math.round(1000*((await duration())-start));
   await p.emulateMedia({reducedMotion:"reduce"});
   await p.waitForSelector("html:not(.effects)");
   assert.equal(await p.locator(".lit").count(),0);
   await p.emulateMedia({reducedMotion:"no-preference"});
   await p.waitForSelector("html.effects");
   await p.goto(base+"/settings");
   const panel=key=>p.click('.settings-nav a[href="#'+key+'"]');
   await p.fill("#settings-query","theme");
   await p.press("#settings-query","Enter");
   await p.waitForSelector("#appearance");
   await p.fill("#settings-query","");
   await p.click("#open-appearance-preview");
   for(const b of await p.locator("[data-preview-screen]").all()){
     await b.click();assert.equal(await b.getAttribute("aria-pressed"),"true");
   }
   for(const name of ["midnight","warm","dark","light"]){
     await p.selectOption("#preview-theme",name);
     assert.equal(await p.getAttribute("html","data-palette"),name);
   }
   await p.keyboard.press("Escape");
   await p.click("[data-mode=light]");
   await panel("manage");await p.click("#manage-temporary");
   await p.waitForSelector("#temporary-manager .history");await p.keyboard.press("Escape");
   await p.waitForSelector("#rail .history");
   await panel("safeguards");await p.click("#open-safety-info");
   await p.waitForSelector("#safety-info");await p.keyboard.press("Escape");
   await panel("data");await p.click("#privacy-link");await p.click("#privacy .close");
   await panel("workspace-options");
   for(const field of await p.locator("#workspace-options select").all()){
     await field.selectOption({index:1});
     const key=await field.getAttribute("data-display");
     assert.equal(await field.inputValue(),await p.getAttribute("html","data-"+key));
   }
   await p.goto(base+"/");
   await p.waitForSelector("#new:enabled");
   await p.fill("#message","What is a headache?");
   await p.waitForSelector("#send:enabled");
   await p.press("#message","Enter");
   assert.equal(await p.locator(".mine").count(),0);
   await p.press("#message","Control+Enter");
   await p.waitForSelector(".reply");
   await p.goto(base+"/settings#workspace-options");
   await p.click("#restore-display");
   assert.equal(await p.getAttribute("html","data-send-key"),"enter");
   await panel("appearance");
   await p.selectOption('[data-display=accent]',"ocean");
   await p.uncheck('[data-display=ambient]');
   await p.click("[data-mode=light]");
   await panel("accessibility");
   await p.uncheck('[data-display=pointer]');
   await p.selectOption('[data-display=text-size]',"medium");
   await p.click("#reduce");await p.click("#large");await p.click("#contrast");
   await p.reload();
   assert.equal(await p.getAttribute("html","data-text-size"),"large");
   assert.equal(await p.getAttribute("html","data-pointer"),"off");
   assert.equal(await p.getAttribute("html","data-accent"),"ocean");
   assert.equal(await p.getAttribute("html","data-ambient"),"off");
   assert.ok(await p.locator("html.reduce.large.contrast:not(.dark)").count());
   await panel("appearance");await p.click("[data-mode=system]");
   await p.waitForSelector("[data-mode=system][aria-pressed=true]");
   await p.emulateMedia({colorScheme:"dark"});
   await p.waitForSelector("html.dark");
   await p.click(".history summary");
   await p.fill("#find-history","no-match");
   await p.waitForFunction(()=>/No matching|No temporary/.test(document.querySelector("#history-note").innerText));
   await p.goto(base+"/account");
   await p.check('input[name="notice"]');
   await p.check('input[name="external_ai"]');
   await p.uncheck('input[name="external_ai"]');
   await p.uncheck('input[name="notice"]');
   await p.fill("#name","Demo Reviewer");
   await p.getByText("Unsaved changes.",{exact:false}).waitFor();
   await p.click("form:has(#name) button.primary");
   await p.waitForURL(base+"/settings#account");
   await p.getByText("Profile saved.",{exact:true}).waitFor();
   await p.goto(base+"/");
   await p.waitForSelector("#message:enabled");
   await p.waitForSelector("#new:enabled");
   const previous=await p.locator("#thread .reply").count();
   const sent=performance.now();await p.fill("#message","What is insomnia?");
   await p.press("#message","Enter");
   await p.locator("#thread .reply").nth(previous).waitFor();log.chatMs=Math.round(performance.now()-sent);
   await p.click(".history summary");
   await p.waitForSelector(".history-row");
   const started=performance.now();
   await p.fill("#find-history","absent-123");
   assert.equal(await p.locator(".history-row:visible").count(),0);
   log.filterAutomationMs=Math.round(performance.now()-started);
   await p.fill("#find-history","");
   assert.ok(await p.locator(".history-row:visible").count());
   await p.goto(base+"/settings");
   await p.click("form[action='/logout'] button");
   await p.waitForURL(base+"/sign-in");
   await p.goto(base+"/reports");
   assert.notEqual(new URL(p.url()).pathname,"/reports");
   await p.setViewportSize({width:390,height:844});
   await p.goto(base+"/sign-in");
   log.phone=await p.evaluate(async()=>{
     const bytes=performance.getEntriesByType("resource").reduce((sum,r)=>sum+r.encodedBodySize,0);
     const gaps=[];
     let last=performance.now();
     for(let i=0;i<24;i++){
       scrollBy({top:36,behavior:"instant"});
       await new Promise(requestAnimationFrame);
       gaps.push(Math.round(performance.now()-last));
       last=performance.now();
     }
     return {bytes,gaps,shift:window.shifts};
   });
   log.interactions=true;
 }
 fs.writeFileSync(out+"/review.json",JSON.stringify(log,null,2)+"\n");
 console.log(log.layouts,log.errors,log.overflow);
 }finally{await browser.close();}
})().catch(e=>{console.error(e.name,e.stack.split("\n").filter(l=>l.includes("integration6.cjs")));process.exitCode=1;});
