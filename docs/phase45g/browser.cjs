const {chromium}=require(process.env.PLAYWRIGHT_CORE || "playwright-core");
const fs=require("node:fs"), assert=require("node:assert/strict");
const mode=process.argv[2] || "offline";
const cases={
 offline:{
  stomach:["My stomach hurts","below my navel","moderate","two days"],
  ear:["My right ear hurts since morning","no"],
  multiple:["I have cough and ear pain"],
  education:["What is dengue?","What causes it?"],
  medication:["Explain aspirin"],
  ambiguous:["I feel pressure somewhere"],
  insufficient:["What is zzqx syndrome?"],
  switch:["I have a cough for two days","My ear hurts"],
  emergency:["I cannot breathe"],
  restore:["I have headache","two days"],
  mobile:["My knee hurts when walking"],
  interrupted:["I have a dry cough"]
 },
 live:{disabled:["My ear hurts"],live:["My stomach hurts for two days"],retry:["What is dengue?"]},
 blocked:{unavailable:["I have a cough"]}
}[mode];
(async()=>{
 const browser=await chromium.launch({headless:true});
 const file=__dirname+"/"+mode+"-browser.json";
 const resume=process.argv.includes("--resume");
 const results=resume?JSON.parse(fs.readFileSync(file)):{};
 const base="http://127.0.0.1:5000";
 try {
  for(const [name,inputs] of Object.entries(cases)){
   if(results[name]?.length===inputs.length) continue;
   if(!resume && name==="restore") await new Promise(resolve=>setTimeout(resolve,62000));
   const page=await browser.newPage({viewport:name==="mobile"?{width:390,height:844}:{width:1280,height:900}});
   await page.route("**/*",r=>new URL(r.request().url()).origin===base?r.continue():r.abort());
   await page.goto(base+"/");
   await page.locator("button.guest").first().click();
   if(!await page.locator("#message").isVisible()) await page.locator("#new").click();
   if(name==="disabled") await page.check("#skip-groq");
   let first;
   if(["interrupted","retry"].includes(name)){
    await page.route("**/api/chat",async route=>{
      const response=await route.fetch();
      assert.equal(response.status(),200);
      if(!first){
       first=await response.json();
       return route.abort();
      }
      assert.deepEqual(await response.json(),first);
      await route.fulfill({response});
    });
   }
   results[name]=[];
   for(const [i,input] of inputs.entries()){
    if(name==="restore" && i){
      const url=page.url();
      await page.goto(base+"/care");
      await page.goto(url);
      assert.equal(await page.locator("#thread .mine").first().innerText(),inputs[0]);
    }
    await page.fill("#message",input);
    const sent=page.waitForResponse(r=>r.url().endsWith("/api/chat"));
    await page.click("#send");
    if(["interrupted","retry"].includes(name)) await page.locator("#error button").click();
    const response=await sent;
    assert.equal(response.status(),200);
    const reply=await response.json();
    const card=page.locator("#thread .reply").nth(i);
    await card.waitFor();
    const rendered=await card.innerText();
    assert(!/medical_evidence|diagnostic|evidence_state|structured_output/.test(rendered));
    if(name==="emergency") assert.equal(reply.level,"emergency");
    if(name==="disabled") assert(rendered.includes("External AI is off"));
    if(name==="unavailable") assert(rendered.includes("unavailable"));
    if(name==="retry") assert(["ai","local"].includes(reply.mode));
    else if(name==="live") assert.equal(reply.mode,"ai");
    else assert.notEqual(reply.mode,"ai");
    if(first) assert.equal(await page.locator("#thread .reply").count(),1);
    const links=await card.locator(".references a").evaluateAll(a=>a.map(e=>e.href));
    assert.deepEqual(links,reply.sources.map(s=>s.url));
    results[name].push({input,rendered,links,mode:reply.mode});
   }
   await page.waitForTimeout(250);
   if(name==="mobile") assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
   await page.screenshot({path:__dirname+"/"+name+".png"});
   console.log(name,results[name].map(r=>r.mode));
   fs.writeFileSync(file,JSON.stringify(results,null,2));
   await page.close();
  }
 } finally {await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1});
