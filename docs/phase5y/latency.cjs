const fs=require("node:fs");
const assert=require("node:assert/strict");
const {chromium}=require("../../.venv/browser/node_modules/playwright-core");
const base="http://127.0.0.1:5000";
(async()=>{
 const b=await chromium.launch({executablePath:process.env.LOCALAPPDATA+"/ms-playwright/chromium-1259/chrome-win64/chrome.exe"});
 try {
  const p=await b.newPage();
  const report={rows:[],errors:[]};
  p.on("pageerror",e=>report.errors.push(e.name));
  p.on("response",r=>{if(r.status()>=400)report.errors.push(r.status())});
  await p.goto(base+"/sign-in");
  assert.ok(await p.isEnabled("#google"));
  await p.click(".guest");
  await p.waitForSelector("#new:enabled");
  assert.match(await p.innerText(".status"),/External AI off/i);
  const cases=[
    ["What causes kidney stones?",/substances in urine/i,"kidneystones"],
    ["What are the symptoms?",/side or back pain/i,"kidneystones"],
    ["What is dengue?",/dengue/i,"dengue"],
    ["I have crushing chest pain and cannot breathe",/emergency/i,null]
  ];
  for(let run=0;run<3;run++){
    if(run) {
      await Promise.all([p.waitForEvent("load"),p.click("#new")]);
      await p.waitForSelector("#new:enabled");
    }
    for(const [i,[message,pattern,slug]] of cases.entries()){
      await p.fill("#message",message);
      const response=p.waitForResponse(r=>r.url()===base+"/api/chat");
      const start=performance.now();
      await p.press("#message","Enter");
      const result=await (await response).json();
      const received=performance.now();
      const card=p.locator(".reply").nth(i);
      await card.waitFor();
      const rendered=performance.now();
      assert.match(await card.innerText(),pattern);
      if(slug){
        const expected="https://medlineplus.gov/"+slug+".html";
        assert.ok(result.sources.length && result.sources.every(s=>s.url===expected));
        assert.equal(await card.locator(".references a").first().getAttribute("href"),expected);
      }else assert.equal(result.level,"emergency");
      report.rows.push({run,turn:i,source:slug,mode:result.mode,level:result.level,
        response_ms:Math.round(received-start),visible_ms:Math.round(rendered-start)});
    }
    await p.reload();
    await p.waitForSelector(".reply.emergency");
  }
  assert.deepEqual(report.errors,[]);
  fs.writeFileSync(__dirname+"/latency.json",JSON.stringify(report,null,2));
  console.log("Verified turns",report.rows.length);
 }finally{await b.close()}
})().catch(e=>{console.error(e.name,e.stack.split("\n").filter(l=>l.includes("latency.cjs")));process.exitCode=1});
