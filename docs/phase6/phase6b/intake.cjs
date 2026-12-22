const {chromium}=require("../../../.venv/browser/node_modules/playwright-core");
const assert=require("node:assert/strict");
const fs=require("node:fs");
const [port,mode]=process.argv.slice(2);
assert.ok(/^\d+$/.test(port) && port!=="5000");
const base="http://127.0.0.1:"+port;
const api=base+"/api/documents";
const [png,pdf,jpeg]=JSON.parse(fs.readFileSync(0,"utf8")).map(s=>Buffer.from(s,"base64"));
const report={layouts:[],ms:{},errors:[]};
const output=process.env.MEDINSIGHT_PHASE6C1==="1"?__dirname+"/../phase6c1":process.env.MEDINSIGHT_PHASE6C==="1"?__dirname+"/../phase6c":__dirname;
const directory=output+"/screens";
fs.mkdirSync(directory,{recursive:true});

(async()=>{
 const browser=await chromium.launch({headless:true,executablePath:process.env.LOCALAPPDATA+"/ms-playwright/chromium-1259/chrome-win64/chrome.exe"});
 try {
  const page=async()=>{
    const p=await browser.newPage({viewport:{width:1280,height:920}});
    p.setDefaultTimeout(45000);
    p.on("pageerror",e=>report.errors.push(e.name));
    p.on("console",m=>{
      if(m.type()==="error" && ![401,404,422].some(n=>m.text().includes(String(n))))report.errors.push("console");
    });
    await p.route("**/*",r=>r.request().url().startsWith(base+"/")?r.continue():r.abort());
    return p;
  };
  const signin=async(p,who)=>{
    await p.goto(base+"/sign-in");
    await p.fill("#email",who+"@example.org");
    await p.fill("#password","synthetic fixture");
    await p.press("#password","Enter");
    await p.waitForURL(base+"/dashboard");
    await p.click("a[href='/reports']");
    await p.waitForSelector("#doc-title");
  };
  const p=await page();
  await signin(p,"a");
  const choose=async(buffer,name="Example.png",mimeType="image/png")=>{
    await p.setInputFiles("#doc-file",{name,mimeType,buffer});
  };
  const wait=async text=>p.waitForFunction(t=>document.querySelector("#doc-status").innerText.includes(t),text);
  const empty=async()=>p.waitForFunction(()=>document.querySelector("#doc-list").innerText.includes("No temporary"));
  const upload=async(buffer,ext,type)=>{
    if(ext==="jpg"){
      await p.check("#doc-ack");
      await p.evaluate(bytes=>{
        const transfer=new DataTransfer();
        transfer.items.add(new File([new Uint8Array(bytes)],"Example.jpg",{type:"image/jpeg"}));
        document.querySelector("#doc-drop").dispatchEvent(new DragEvent("drop",{dataTransfer:transfer}));
      },[...buffer]);
      await wait("Ready to upload");
    }else await choose(buffer,"Example."+ext,type);
    await p.check("#doc-ack");
    const start=performance.now();
    const result=p.waitForResponse(r=>r.url()===api+"/content" && r.status()===201);
    await p.click("#doc-upload");
    const id=(await (await result).json()).id;
    await wait("Upload accepted");
    await p.waitForSelector(".doc-item");
    report.ms[ext]=Math.round(performance.now()-start);
    return id;
  };
  const remove=async()=>{
    p.once("dialog",d=>d.accept());
    const start=performance.now();
    await p.click(".doc-item button[aria-label^='Delete']");
    await empty();
    report.ms.delete=Math.round(performance.now()-start);
  };
  await empty();
  if(mode==="expiry"){
    await upload(png,"png","image/png");
    await empty();
    assert.equal((await (await p.request.get(api)).json()).items.length,0);
    report.expired=true;
  }else{
    await p.focus("#doc-browse");
    const chooser=p.waitForEvent("filechooser");
    await p.keyboard.press("Enter");
    await (await chooser).setFiles({name:"Example.png",mimeType:"image/png",buffer:png});
    assert.ok(await p.isDisabled("#doc-upload"));
    await p.focus("#doc-ack");
    await p.keyboard.press("Space");
    assert.ok(await p.isEnabled("#doc-upload"));
    await p.click("#doc-cancel");
    await choose(Buffer.alloc(5242881));
    await wait("too large");
    await choose(Buffer.from("not an image"));
    await p.click("#doc-upload");
    await wait("Validation failed");
    await empty();
    await choose(png);
    await p.route(api+"/content",async r=>{await new Promise(resolve=>setTimeout(resolve,1200));await r.continue().catch(()=>{});},{times:1});
    const started=p.waitForRequest(r=>r.url()===api+"/content");
    await p.click("#doc-upload");
    await started;
    await p.click("#doc-cancel");
    await wait("Upload cancelled");
    await empty();
    report.cancellation=true;
    const id=await upload(pdf,"pdf","application/pdf");
    await p.reload();
    await p.waitForSelector(".doc-item");
    assert.match(await p.innerText(".doc-item"),/Validated/);
    const meta=await p.request.get(api+"/metadata",{headers:{"X-Document":id}});
    assert.equal(meta.status(),200);
    assert.equal((await meta.json()).extraction_available,false);
    report.refreshed=true;
    const other=await page();
    await other.goto(base+"/sign-in");
    await other.click(".guest");
    await other.waitForSelector("#new");
    assert.equal((await other.request.get(api)).status(),401);
    await other.goto(base+"/reports");
    assert.equal(other.url(),base+"/sign-in");
    await signin(other,"b");
    const csrf=await other.getAttribute("meta[name=csrf-token]","content");
    const headers={"X-CSRF-Token":csrf,"X-Document":id};
    assert.equal((await (await other.request.get(api)).json()).items.length,0);
    assert.equal((await other.request.get(api+"/metadata",{headers})).status(),404);
    assert.equal((await other.request.post(api+"/delete",{headers})).status(),404);
    report.isolated=true;
    await other.close();
    for(const width of [320,390,768,1280,1600])for(const theme of ["light","dark"]){
      await p.setViewportSize({width,height:1000});
      if(await p.evaluate(()=>document.documentElement.classList.contains("dark"))!==(theme==="dark"))
        await p.click("[data-theme]");
      await p.waitForFunction(t=>document.documentElement.classList.contains("dark")===(t==="dark"),theme);
      await p.locator(".documents").evaluate(el=>el.scrollIntoView({behavior:"instant",block:"start"}));
      const ok=await p.evaluate(()=>[...document.querySelectorAll("html,main,.page-body,.documents,.doc-item,.doc-drop")].every(e=>e.scrollWidth<=e.clientWidth+1));
      assert.ok(ok,"overflow at "+width);
      report.layouts.push([width,theme]);
      await p.screenshot({path:directory+"/documents-"+width+"-"+theme+".png",animations:"disabled"});
    }
    await remove();
    await upload(jpeg,"jpg","image/jpeg");
    report.drop=true;
    await remove();
    await upload(png,"png","image/png");
    await p.goto(base+"/settings");
    await p.click("form[action='/logout'] button");
    await p.waitForURL(base+"/sign-in");
    assert.equal((await p.request.get(api)).status(),401);
    report.logout=true;
  }
  assert.deepEqual(report.errors,[]);
  fs.writeFileSync(output+"/"+mode+"-intake.json",JSON.stringify(report,null,2)+"\n");
  console.log("PASS",mode,report.ms);
 }finally{await browser.close();}
})().catch(e=>{console.error(e.name,e.stack.split("\n").filter(line=>line.includes("intake.cjs")).slice(-3));process.exitCode=1;});
