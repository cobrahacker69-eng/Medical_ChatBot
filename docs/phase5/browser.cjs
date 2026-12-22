const {chromium} = require("../../.venv/browser/node_modules/playwright-core");
const fs = require("node:fs");
const assert = require("node:assert/strict");
const [url,executablePath,mode] = process.argv.slice(2);
assert.match(url,/^http:\/\/127\.0\.0\.1:\d+$/);
const output = process.env.MEDINSIGHT_PHASE6C1==="1"?__dirname+"/../phase6/phase6c1":process.env.MEDINSIGHT_PHASE6C === "1" ? __dirname + "/../phase6/phase6c" :
  process.env.MEDINSIGHT_PHASE6B === "1" ? __dirname + "/../phase6/phase6b" :
  process.env.MEDINSIGHT_PHASE6A === "1" ? __dirname + "/../phase6" :
  __dirname + (process.env.MEDINSIGHT_PHASE5Y === "1" ? "/../phase5y" : "/../phase5x");
const dir = output + "/screens/persistence";
fs.mkdirSync(dir,{recursive:true});

(async()=>{
 const browser = await chromium.launch({executablePath,headless:true});
 try {
  const p = await browser.newPage({viewport:{width:1280,height:900}});
  const errors = [];
  p.on("pageerror",e=>errors.push(e.message));
  await p.route("**/*",route=>route.request().url().startsWith(url+"/") ? route.continue() : route.abort());
  p.setDefaultTimeout(process.env.MEDINSIGHT_PHASE5Y==="1" || process.env.MEDINSIGHT_PHASE6A==="1" ? 30000 : 6000);
  const goto = async path => {
    const r = await p.goto(url+path);
    assert.equal(r.status(),mode==="offline" && path==="/library"?503:200,path);
  };
  async function shot(name) {
    console.log("capture",name);
    await p.screenshot({path:dir+"/"+name+".png",animations:"disabled"});
  }
  const click = async name=>{
    const button=p.getByRole("button",{name,exact:true}).first();
    if(process.env.MEDINSIGHT_PHASE6B==="1"){
      await button.waitFor();
      if(await button.evaluate(el=>el.classList.contains("ask")))
        await p.waitForFunction(()=>[...document.querySelectorAll(".ask")].every(el=>typeof el.onclick==="function"));
    }
    await button.click();
  };
  const send = async (text,n) => {
    await p.fill("#message",text);
    await p.press("#message","Enter");
    await p.locator(".reply").nth(n-1).waitFor();
  };
  await goto("/sign-in");
  await p.fill('[name=email]',"demo@example.org");
  await p.fill('[name=password]',"synthetic fixture");
  await p.press('[name=password]',"Enter");
  await p.waitForURL(url+"/dashboard");
  if(mode==="offline"){
    await goto("/library");
    await p.getByRole("alert").waitFor();
    await shot("database-unavailable");
    return;
  }
  await goto("/settings");
  await p.locator("#data").scrollIntoViewIfNeeded();
  await shot("privacy");
  await click("Withdraw and delete saved conversations");
  await click("Confirm");
  await click("Allow saved conversations");
  await shot("consent");
  await click("Confirm");
  await click("Export my data");
  await shot("export");
  const [download] = await Promise.all([p.waitForEvent("download"),click("Confirm")]);
  assert.equal(download.suggestedFilename(),"workspace.ndjson");
  await download.delete();
  await goto("/health");
  await shot("profile");
  const med=p.locator("section").filter({hasText:"Allergies"}).last();
  await med.locator("summary").first().click();
  await med.locator("[name=name]").first().fill("Synthetic example");
  await click("Save entry");
  await p.locator("summary").filter({hasText:"Synthetic example"}).click();
  await shot("memory");
  await goto("/library");
  await click("New saved chat");
  await p.waitForSelector("#storage:text('Saved /')");
  await send("I have a cough",1);
  await shot("active");
  await p.reload();
  await p.waitForSelector(".reply");
  await shot("restored");
  await p.route("**/api/saved/chat",async route=>{
    await route.fetch();
    await route.abort();
  },{times:1});
  await p.fill("#message","for three days");
  await p.press("#message","Enter");
  await click("Retry");
  await p.locator(".reply").nth(1).waitFor();
  await p.reload();
  await p.locator(".reply").nth(1).waitFor();
  assert.equal(await p.locator(".reply").count(),2);
  await goto("/library");
  await p.fill("[name=title]","Learning session");
  await click("Rename");
  await p.fill("[name=query]","Learning");
  await click("Search");
  await p.waitForSelector("[data-saved]");
  await shot("history");
  await click("Delete conversation");
  await shot("delete");
  await p.keyboard.press("Escape");
  await click("View timeline");
  await p.waitForSelector("article");
  await shot("timeline");
  await p.locator("article summary").first().click();
  await p.fill("[name=day]","2000-01-01");
  await click("Filter");
  await p.getByText("No saved exchanges for these filters.").waitFor();
  await p.getByText("Show all",{exact:true}).click();
  await click("Open conversation");
  await p.locator(".reply").nth(1).waitFor();
  await goto("/library");
  await click("Delete conversation");
  await p.locator("dialog[open] [name=confirm]").click();
  await goto("/library");
  assert.equal(await p.locator("section [data-saved]").count(),0);
  await goto("/dashboard");
  await shot("dashboard");
  await p.click("#new");
  await p.waitForURL(url+"/");
  await shot("temporary");
  await send("I have chest pressure",1);
  await p.waitForSelector(".reply.emergency");
  await shot("emergency");
  const results=[];
  for (const width of [320,390,768,1280,1600]){
    await p.setViewportSize({width,height:width<700?820:950});
    for (const path of ["/dashboard","/","/library","/health","/timeline","/settings"]){
      await goto(path);
      if(path==="/") await p.waitForSelector(".reply.emergency");
      const overflow=await p.evaluate(()=>[document.documentElement,...document.querySelectorAll("main,.page-scroll,#scroll,.page-body,header,footer")].filter(e=>e.scrollWidth>e.clientWidth+1).map(e=>e.id||e.className||e.tagName));
      results.push({width,path,overflow});
      if(width===390 && path==="/dashboard"){
        await p.click("#show");
        await shot("mobile-navigation");
        await p.keyboard.press("Escape");
      }
      if(width===320 && path==="/") await shot("small-chat");
    }
  }
  await p.selectOption("#theme","dark");
  await goto("/dashboard");
  await p.waitForSelector("html.dark");
  await shot("dark");
  await goto("/");
  await p.waitForSelector(".reply.emergency");
  await shot("dark-emergency");
  fs.writeFileSync(output+"/persistence-widths.json",JSON.stringify(results,null,2));
  console.log("overflow",JSON.stringify(results.filter(r=>r.overflow.length)));
  assert.deepEqual(errors,[]);
  assert.ok(results.every(r=>!r.overflow.length));
 } finally {await browser.close();}
})().catch(e=>{console.error(e.message.slice(0,500));process.exitCode=1});
