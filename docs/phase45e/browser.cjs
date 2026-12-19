const {chromium}=require(process.env.PLAYWRIGHT_CORE || "playwright-core");
const fs=require("node:fs"), assert=require("node:assert/strict");
const cases={
 stomach:["My stomach hurts","below my navel","moderate","two days","unchanged"],
 ear:["My ear hurts","no","right","two days","mild"],
 respiratory:["I have cough and fever","both started yesterday"],
 location:["My right ear hurts","Actually it is my left ear"],
 duration:["I have a cough for two days","Actually three days"],
 switch:["I have headache for two days","My knee hurts"],
 family:["I have a cough","My mother has a rash"],
 escalation:["I have fever","I cannot breathe"],
 warning:["My chest hurts","new issue: headache"],
 refresh:["I have headache","two days"],
 navigation:["My left ear hurts","no"],
 education:["I have cough for two days","What is dengue?","back to my cough"]
};
(async()=>{
 const browser=await chromium.launch({headless:true});
 const results=process.argv.includes("--resume")?require("./conversations.json"):{};
 try {
  for(const [name,inputs] of Object.entries(cases)){
   if(results[name]?.length===inputs.length) continue;
   if(!process.argv.includes("--resume") && name==="warning") await new Promise(resolve=>setTimeout(resolve,61000));
   const context=await browser.newContext({viewport:name==="ear"?{width:390,height:844}:{width:1280,height:900}});
   const page=await context.newPage();
   await page.context().route("**/*",r=>new URL(r.request().url()).hostname==="127.0.0.1"?r.continue():r.abort());
   await page.goto("http://127.0.0.1:5000/");
   await page.locator("button.guest").first().click();
   if(!await page.locator("#message").isVisible()) await page.locator("#new").click();
   results[name]=[];
   for(const [i,input] of inputs.entries()){
    if(i===1 && ["refresh","navigation"].includes(name)){
     const url=page.url();
     if(name==="refresh") await page.reload();
     else for(const path of ["/care","/emergency","/preferences","/settings"]){
      await page.goto(new URL(path,url).href);
      await page.goto(url);
      await page.locator("#thread .reply").first().waitFor();
     }
     assert.equal(await page.locator("#thread .mine").first().innerText(),inputs[0]);
     const tab=await page.context().newPage();
     await tab.goto(url);
     assert.equal(await tab.locator("#thread .mine").first().innerText(),inputs[0]);
     await tab.close();
    }
    await page.fill("#message",input);
    const sent=page.waitForResponse(r=>r.url().endsWith("/api/chat"));
    await page.click("#send");
    const response=await sent;
    assert.equal(response.status(),200);
    const reply=await response.json();
    const card=page.locator("#thread .reply").nth(i);
    await card.waitFor();
    const rendered=await card.innerText();
    assert(!/medical_evidence|diagnostic|evidence_state/.test(rendered));
    const links=await card.locator(".references a").evaluateAll(a=>a.map(e=>e.href));
    assert.deepEqual(links,reply.sources.map(s=>s.url));
    if(i && ["warning","escalation"].includes(name)) assert.equal(reply.level,"emergency");
    results[name].push({input,rendered,links});
   }
   await page.waitForTimeout(250);
   await page.screenshot({path:__dirname+"/"+name+".png"});
   fs.writeFileSync(__dirname+"/conversations.json",JSON.stringify(results,null,2));
   console.log(name,inputs.length);
   await context.close();
  }
 } finally {await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1});
