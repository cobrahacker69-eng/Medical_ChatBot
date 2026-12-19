// Run after start-local.ps1 -GuestOnly. Use an existing Playwright Core installation.
const {chromium} = require(process.env.PLAYWRIGHT_CORE || "playwright-core");
const fs = require("node:fs");
const path = require("node:path");
const assert = require("node:assert/strict");
const cases = [
  ["stomach",["My stomach is hurting from two days"]],
  ["ear",["My left ear has been aching since morning"]],
  ["timelines",["I have had a cough for five days, but my ear started hurting this morning."]],
  ["correction",["My left ear hurts","Actually my right ear hurts"]],
  ["switch",["I have stomach pain for two days","My ear hurts since morning"]],
  ["absent",["I have a cough but no fever"]],
  ["emergency",["My chest feels tight"]],
  ["ambiguous",["I feel pressure"]],
  ["greeting",["Hello"]],
  ["spelling",["I have a headeche"]]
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
        for (const value of [reply.answer,reply.question,reply.action].filter(Boolean)) {
          assert(rendered.includes(value),value);
        }
        results[name].push({input,rendered});
        console.log(name,reply.level,reply.summary,reply.question);
        if(name==="emergency") assert.equal(reply.level,"emergency");
        if(name==="switch" && i) assert(!reply.summary.includes("two days"));
      }
      await page.waitForTimeout(250);
      await page.screenshot({path:path.join(__dirname,name+".png")});
      await page.close();
    }
    fs.writeFileSync(path.join(__dirname,"conversations.json"),JSON.stringify(results,null,2));
  } finally {await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
