// Run after start-local.ps1 -GuestOnly. Use an existing Playwright Core installation.
const {chromium} = require(process.env.PLAYWRIGHT_CORE || "playwright-core");
const fs = require("node:fs");
const path = require("node:path");
const assert = require("node:assert/strict");
const cases = [
  ["stomach",["My stomach hurts for two days"]],
  ["ear",["My right ear hurts since morning"]],
  ["headache",["I have a headache and dizziness"]],
  ["cough",["I have a cough, fever and body aches"]],
  ["knee",["My knee hurts when I walk"]],
  ["rash",["I have a skin rash"]],
  ["urinary",["I have urinary discomfort"]],
  ["dengue",["What is dengue?"]],
  ["multiple",["I have had a cough for five days, but my ear started hurting this morning."]],
  ["ambiguous",["I feel pressure somewhere"]],
  ["emergency",["My chest feels tight"]],
  ["insufficient",["My wrist joint aches"]]
];
(async()=>{
  const browser=await chromium.launch({headless:true});
  try {
    const results = {};
    for (const [name,turns] of cases) {
      const page=await browser.newPage({viewport:{width:1320,height:940}});
      page.setDefaultTimeout(8000);
      await page.route("**/*",r=>new URL(r.request().url()).hostname==="127.0.0.1"?r.continue():r.abort());
      await page.goto("http://127.0.0.1:5000/");
      await page.locator("button.guest").first().click();
      if (!await page.locator("#message").isVisible()) {
        console.log(page.url(),(await page.locator("body").innerText()).slice(0,400));
        await page.locator("#new").click();
      }
      results[name]=[];
      for (const [i,input] of turns.entries()) {
        await page.fill("#message",input);
        const sent=page.waitForResponse(r=>r.url().endsWith("/api/chat"));
        await page.click("#send");
        const response=await sent;
        assert.equal(response.status(),200);
        const reply=await response.json();
        const card=page.locator("#thread .reply").nth(i);
        await card.waitFor();
        assert.equal(await page.locator("#thread .mine").nth(i).innerText(),input);
        const rendered=await card.innerText();
        for (const value of [reply.guidance,...(reply.education||[]),reply.question,reply.action].filter(Boolean)) {
          assert(rendered.includes(value),value);
        }
        const links=await card.locator(".references a").evaluateAll(a=>a.map(e=>e.href));
        assert.deepEqual(links,reply.sources.map(s=>s.url));
        assert(!/medical_evidence|diagnostic|structured_output/.test(rendered));
        if (name==="emergency") assert(!links.length && !reply.question);
        if (reply.action && !["urgent","emergency"].includes(reply.level)) assert(await card.locator('a[href="/care"]').count());
        results[name].push({input,rendered,links});
        console.log(name,reply.level,reply.summary,reply.question);
        if(name==="emergency") assert.equal(reply.level,"emergency");
      }
      await page.waitForTimeout(250);
      await page.screenshot({path:path.join(__dirname,name+".png")});
      await page.close();
    }
    fs.writeFileSync(path.join(__dirname,"conversations.json"),JSON.stringify(results,null,2));
  } finally {await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
