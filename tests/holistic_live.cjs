// Public local pages only. No credentials, provider requests or real messages.
const {chromium}=require("../.venv/browser/node_modules/playwright-core");
const assert=require("node:assert/strict");
const fs=require("node:fs");
const base="http://127.0.0.1:5000",out="docs/holistic/final";
(async()=>{
  const browser=await chromium.launch({executablePath:process.env.LOCALAPPDATA+"/ms-playwright/chromium-1259/chrome-win64/chrome.exe"});
  try{
    const p=await browser.newPage();
    let navigations=0,attempts=0;
    p.on("framenavigated",()=>navigations++);
    await p.route("**/*",route=>{
      const r=route.request();
      if(r.url()===base+"/auth/google"){
        attempts++;
        return route.fulfill({status:503,json:{error:"Synthetic provider unavailable"}});
      }
      return r.method()==="GET"&&r.url().startsWith(base+"/")?route.continue():route.abort();
    });
    await p.goto(base+"/sign-in");
    await p.waitForSelector("#google:enabled");
    for(const width of [1280,390])for(const dark of [false,true]){
      await p.setViewportSize({width,height:940});
      if(Boolean(await p.locator("html.dark").count())!==dark)await p.click("[data-theme]");
      await p.screenshot({path:out+"/entry-"+width+"-"+(dark?"dark":"light")+".png",animations:"disabled"});
      await p.locator(".form-side .card").screenshot({path:out+"/form-"+width+"-"+(dark?"dark":"light")+".png",animations:"disabled"});
      await p.evaluate(()=>scrollTo({top:0,behavior:"instant"}));
    }
    assert.equal(navigations,1);
    for(let i=0;i<2;i++){
      assert.ok(await p.evaluate(()=>{
        const button=document.querySelector("#google");
        button.click();
        button.click();
        return button.disabled&&button.getAttribute("aria-busy")==="true";
      }));
      await p.waitForSelector("#google:enabled");
      assert.equal(await p.innerText("#google-error"),"Synthetic provider unavailable");
    }
    assert.equal(attempts,2);
    await p.reload();
    assert.equal(await p.locator("html.dark").count(),1);
    await p.locator(".tour-reader summary").click();
    await p.locator(".tour-reader s").waitFor();
    await p.locator(".tour-reader").screenshot({path:out+"/report-demo.png"});
    await p.goto(base+"/register");
    await p.check('[name="notice"]');
    await p.uncheck('[name="notice"]');
    assert.equal(await p.locator("html.dark").count(),1);
    fs.writeFileSync(out+"/live.json",JSON.stringify({providerButton:true,interceptedFailures:attempts,
      duplicateBlocked:true,themeReloads:0,darkPersisted:true,reportDemo:true,noticeToggle:true},null,2)+"\n");
  }finally{await browser.close();}
})().catch(e=>{console.error(e.name,e.stack.split("\n").filter(l=>l.includes("holistic_live.cjs")));process.exitCode=1;});
