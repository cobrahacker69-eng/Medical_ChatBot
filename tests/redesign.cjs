const {chromium}=require("../.venv/browser/node_modules/playwright-core");
const assert=require("node:assert/strict"),fs=require("node:fs");
const [port,phase]=process.argv.slice(2);
assert.ok(/^\d+$/.test(port)&&port!=="5000"&&["before","after","final"].includes(phase));
const base="http://127.0.0.1:"+port,out="docs/phase6x1/"+phase;
const auditSource=fs.readFileSync("docs/phase5x/browser.cjs","utf8");
const inspectLayout=require("node:vm").runInNewContext("("+auditSource.slice(auditSource.indexOf("function inspectLayout"),auditSource.indexOf("(async()=>"))+")");
fs.mkdirSync(out,{recursive:true});
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.LOCALAPPDATA+"/ms-playwright/chromium-1259/chrome-win64/chrome.exe"});
 try{
 const p=await browser.newPage();
 p.setDefaultTimeout(20000);
 const log={pages:{},errors:[],layouts:0,overflow:[],changes:[]};
 p.on("pageerror",e=>log.errors.push(e.name));
 await p.route("**/*",r=>r.request().url().startsWith(base+"/")?r.continue():r.abort());
 if(phase==="final")await p.addInitScript(()=>{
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
   const capture=["sign-in","dashboard","reports","chat","settings","care","emergency"].includes(name);
   log.pages[name]=await p.evaluate(()=>({route:location.pathname,load:Math.round(performance.now()),nodes:document.querySelectorAll("*").length,controls:[...document.querySelectorAll("button,input,select,a,summary")].map(e=>e.getAttribute("aria-label")||e.id||e.name||e.tagName)}));
   for(const width of [320,375,390,768,1024,1280,1440]){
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
       if(phase==="final"){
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
   if(phase==="final"){
     log.pages[name].resources=await p.evaluate(()=>({
       bytes:performance.getEntriesByType("resource").reduce((sum,r)=>sum+r.encodedBodySize,0),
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
   await p.fill("#area","Bengaluru");
   await p.click("#care-search button.primary");
   await p.waitForSelector("#care-results article");
   const first=await p.locator("#care-results strong").first().innerText();
   await p.fill("#facility-query","no-such-facility");
   assert.equal(await p.locator("#care-results article").count(),0);
   await p.fill("#facility-query",first);
   assert.ok(await p.locator("#care-results article").count());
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
   await p.click("[data-mode=light]");
   await p.click("#reduce");await p.click("#large");await p.click("#contrast");
   await p.reload();
   assert.ok(await p.locator("html.reduce.large.contrast:not(.dark)").count());
   await p.click("[data-mode=system]");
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
   await p.fill("#message","What is insomnia?");
   await p.press("#message","Enter");
   await p.waitForSelector(".reply");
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
})().catch(e=>{console.error(e.name,e.stack.split("\n").filter(l=>l.includes("redesign.cjs")));process.exitCode=1;});
