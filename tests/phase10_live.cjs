const { chromium } = require("../.venv/browser/node_modules/playwright-core");
const assert = require("node:assert/strict");
const fs = require("node:fs");
(async () => {
  const browser = await chromium.launch({
    executablePath: process.env.LOCALAPPDATA+"/ms-playwright/chromium-1259/chrome-win64/chrome.exe"
  });
  const base = "http://127.0.0.1:5000";
  try {
    const p = await browser.newPage();
    await p.route("**/*", r => new URL(r.request().url()).origin === base ? r.continue() : r.abort());
    const results = [];
    for (const width of [390,1366]) {
      await p.setViewportSize({width,height:860});
      await p.goto(base+"/reports");
      assert(await p.isVisible("#email") && await p.isVisible("#google"));
      assert(!await p.isVisible("#doc-file"));
      assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1));
      results.push({width, destination:new URL(p.url()).pathname, protected:true});
    }
    fs.writeFileSync("docs/phase10/live.json",JSON.stringify(results,null,2)+"\n");
  } finally { await browser.close(); }
})().catch(e=>{console.error(e.name);process.exitCode=1;});
