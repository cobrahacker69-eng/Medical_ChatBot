const {chromium}=require(process.env.PLAYWRIGHT_CORE || "playwright-core");
const fs=require("node:fs"), assert=require("node:assert/strict");
const cases={
  immediate:["emergency","I swallowed bleach"],
  urgent:["urgent","I have sudden hearing loss"],
  incomplete:["undetermined","I feel pressure somewhere"],
  education:["information","What is dengue?"],
  deterioration:["emergency","I have a cough","I cannot breathe"],
  retention:["emergency","My chest hurts","new issue: headache"],
  family:["emergency","My baby is hard to wake"],
  negated:["undetermined","I have no chest pain"],
  history:["clinical_review","I had a seizure years ago"],
  crisis:["urgent","I have thoughts of self harm"],
  assistance:["emergency","I am gasping"],
  care:["urgent","I have blood in urine"],
  mobile:["emergency","My speech is slurred"],
  offline:["emergency","I am dehydrated and confused"]
};
(async()=>{
 const browser=await chromium.launch({headless:true});
 const resume=process.argv.includes("--resume");
 const results=resume?require("./conversations.json"):{};
 const base="http://127.0.0.1:5000";
 try {
  for(const [name,[level,...inputs]] of Object.entries(cases)){
   if(results[name]?.length===inputs.length) continue;
   if(!resume && name==="crisis") await new Promise(resolve=>setTimeout(resolve,65000));
   const page=await browser.newPage({viewport:name==="mobile"?{width:390,height:844}:{width:1280,height:900}});
   await page.route("**/*",r=>new URL(r.request().url()).origin===base?r.continue():r.abort());
   await page.addInitScript(()=>{navigator.geolocation.getCurrentPosition=()=>{window.locationRequested=true}});
   if(name==="assistance"){
     await page.goto(base+"/emergency");
     assert.equal(await page.locator('a[href="tel:112"]').count(),1);
   }
   await page.goto(base+"/");
   await page.locator("button.guest").first().click();
   if(!await page.locator("#message").isVisible()) await page.locator("#new").click();
   results[name]=[];
   for(const [i,input] of inputs.entries()){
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
    if(i===inputs.length-1) assert.equal(reply.level,level,name);
    if(["urgent","emergency"].includes(reply.level)){
      assert(!reply.sources.length && !reply.question);
      assert(rendered.includes(reply.action));
      assert.equal(await card.locator('a[href="/emergency"]').count(),1);
    }
    if(reply.level==="emergency"){
      assert(rendered.includes("112"));
      assert.equal(await card.locator('a[href="/care"]').count(),0);
    }
    if(name==="crisis") assert.equal(await card.locator('a[href^="tel:"]').count(),1);
    if(name==="education") assert(rendered.includes("MedlinePlus"));
    results[name].push({input,rendered,level:reply.level});
   }
   await page.waitForTimeout(250);
   if(name==="mobile") assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
   await page.screenshot({path:__dirname+"/"+name+".png"});
   if(name==="care" || name==="assistance"){
     const path=name==="care"?"/care":"/emergency";
     await page.locator('#thread .reply a[href="'+path+'"]').first().click();
     await page.waitForURL(base+path);
     if(name==="care"){
       assert(!await page.evaluate(()=>window.locationRequested));
       await page.fill("#area","Bengaluru");
       const sent=page.waitForResponse(r=>r.url().endsWith("/api/care"));
       await page.click('#care-search button[type="submit"]');
       assert.equal((await sent).status(),200);
       await page.locator("#care-results article").first().waitFor();
       assert(!await page.evaluate(()=>window.locationRequested));
     }
     await page.screenshot({path:__dirname+"/"+name+"-page.png"});
   }
   console.log(name,level);
   fs.writeFileSync(__dirname+"/conversations.json",JSON.stringify(results,null,2));
   await page.close();
  }
 } finally {await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1});
