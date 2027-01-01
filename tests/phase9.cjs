const {chromium}=require("../.venv/browser/node_modules/playwright-core");
const fs=require("node:fs"),assert=require("node:assert/strict");
const [port,phase]=process.argv.slice(2),base="http://127.0.0.1:"+port;
assert(["before","after"].includes(phase)&&/^\d+$/.test(port)&&port!=="5000");
(async()=>{
 const b=await chromium.launch({executablePath:process.env.LOCALAPPDATA+"/ms-playwright/chromium-1259/chrome-win64/chrome.exe"});
 try{
 const p=await b.newPage(),log={dashboard:[],errors:[],layouts:0,overflow:[]};
 p.setDefaultTimeout(7000);
 p.on("pageerror",e=>log.errors.push(e.message));
 await p.goto(base+"/sign-in");
 await p.fill("#email","a@example.org");await p.fill("#password","synthetic fixture");
 await p.press("#password","Enter");await p.waitForURL(base+"/dashboard");
 for(let i=0;i<6;i++){
  if(i)await p.reload();
  log.dashboard.push(await p.evaluate(()=>{
   const n=performance.getEntriesByType("navigation")[0];
   return {ttfb:n.responseStart,dom:n.domContentLoadedEventEnd,load:n.loadEventEnd,bytes:performance.getEntriesByType("resource").reduce((n,r)=>n+r.transferSize,0)};
  }));
 }
 if(phase==="after"){
  await p.emulateMedia({reducedMotion:"reduce"});
  log.reducedMotion=await p.evaluate(()=>matchMedia("(prefers-reduced-motion: reduce)").matches);
  await p.goto(base+"/");
  await p.fill("#message","Find a nearby clinic");
  await p.press("#message","Enter");
  await p.waitForSelector(".reply a[href*=clinic]");
  await p.focus("#review-open");await p.keyboard.press("Enter");
  await p.fill("#review-note","Correction for synthetic example");await p.click("#review-save");
  await p.waitForSelector("#review-facts strong:has-text('Your correction')");
  await p.keyboard.press("Escape");await p.reload();
  await p.waitForSelector(".reply");await p.click("#review-open");
  await p.waitForFunction(()=>document.querySelector("#review-note").value==="Correction for synthetic example");
  await p.click("#review-close");log.summary=true;
  await p.click("#details");assert(await p.isVisible("#privacy"));
  await p.keyboard.press("Escape");log.privacy=true;
  for(const route of ["/","/dashboard","/reports","/care","/emergency","/settings","/notice","/assessment"]){
   for(const theme of ["light","warm","dark","midnight","system"]){
    await p.evaluate(t=>localStorage.setItem("display-theme",t),theme);
    const response=await p.goto(base+route);assert(response.ok(),route);
    for(const width of [390,1366]){
     await p.setViewportSize({width,height:880});
     await p.waitForTimeout(80);
     if(await p.evaluate(()=>document.documentElement.scrollWidth>innerWidth+1))log.overflow.push([route,width,theme]);
     log.layouts++;
    }
   }
  }
 }
 if(phase==="after"){
  const guest=await b.newPage();
  for(const theme of ["light","warm","dark","midnight","system"]){
   await guest.goto(base+"/sign-in");
   await guest.evaluate(t=>localStorage.setItem("display-theme",t),theme);
   await guest.reload();assert(await guest.isVisible("#email"));
   for(const width of [390,1366]){
    await guest.setViewportSize({width,height:880});
    if(await guest.evaluate(()=>document.documentElement.scrollWidth>innerWidth+1))log.overflow.push(["sign-in",width,theme]);
    log.layouts++;
   }
  }
 }
 fs.writeFileSync("docs/phase9/"+phase+".json",JSON.stringify(log,null,2)+"\n");
 assert.equal(log.layouts,90);assert(log.reducedMotion && log.summary && log.privacy);
 assert.deepEqual(log.errors,[]);assert.deepEqual(log.overflow,[]);
 console.log(log);
 }finally{await b.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
