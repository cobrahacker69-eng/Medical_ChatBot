const {chromium}=require("../.venv/browser/node_modules/playwright-core");
const fs=require("node:fs"),assert=require("node:assert/strict");
(async()=>{
 const b=await chromium.launch({executablePath:process.env.LOCALAPPDATA+"/ms-playwright/chromium-1259/chrome-win64/chrome.exe"});
 try{
  const base="http://127.0.0.1:5000",p=await b.newPage({viewport:{width:390,height:860}});
  const log={errors:[],external:0};
  p.setDefaultTimeout(9000);
  const login=await b.newPage();
  await login.route("**/*",route=>{
    const url=new URL(route.request().url());
    if(url.origin===base)return route.continue();
    log.googleEntry=url.protocol==="https:" && url.hostname.endsWith(".supabase.co")
      && url.pathname==="/auth/v1/authorize" && url.searchParams.get("provider")==="google"
      && url.searchParams.has("code_challenge");
    return route.abort();
  });
  await login.goto(base+"/sign-in");
  await login.focus("#google");
  await login.keyboard.press("Enter");
  for(let i=0;i<40 && log.googleEntry===undefined;i++)await login.waitForTimeout(100);
  assert(log.googleEntry);await login.close();
  for(const path of ["/livez","/readyz"]){
    const probe=await p.goto(base+path);
    assert(probe.ok());log[path]=probe.status();
  }
  p.on("pageerror",e=>log.errors.push(e.name));
  await p.route("**/*",r=>{
    if(r.request().url().startsWith(base+"/"))return r.continue();
    log.external++;return r.abort();
  });
  await p.goto(base+"/sign-in");
  log.googleEnabled=await p.isEnabled("#google");
  await p.click('form[action="/guest"] button');
  await p.waitForSelector("#message");
  await p.fill("#message","Find a hospital near me");
  await p.press("#message","Enter");
  await p.waitForSelector(".reply a[href*=hospital]");
  await p.click("#review-open");await p.waitForSelector("#review-facts strong");
  await p.screenshot({path:"docs/phase9/mobile.png"});
  await p.keyboard.press("Escape");
  await p.setViewportSize({width:1400,height:920});
  await p.fill("#message","I have crushing chest pressure");
  await p.press("#message","Enter");
  await p.waitForSelector(".reply.emergency");
  log.emergency=true;
  await p.screenshot({path:"docs/phase9/desktop.png"});
  const result=await p.evaluate(async()=>post("reset",{conversation}));
  assert(result.cleared);log.cleared=true;
  await p.goto(base+"/care");await p.click("#care-search button.primary");
  await p.waitForSelector("#pick-0");
  log.directory=await p.innerText("#care-results h2");
  console.log(log);
  fs.writeFileSync("docs/phase9/live.json",JSON.stringify(log,null,2)+"\n");
 }finally{await b.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
