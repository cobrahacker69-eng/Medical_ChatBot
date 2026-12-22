// Loopback only. Never print document bodies, URLs with parameters, or account data.
const {chromium}=require("../../../.venv/browser/node_modules/playwright-core");
const fs=require("node:fs");
const assert=require("node:assert/strict");
const [port,mode]=process.argv.slice(2);
assert.ok(/^\d+$/.test(port) && port!=="5000");
const base="http://127.0.0.1:"+port, api=base+"/api/documents";
const [mixed,png,jpeg,scan,long,small,missing,empty]=JSON.parse(fs.readFileSync(0,"utf8")).map(s=>Buffer.from(s,"base64"));
const log={ms:{},layouts:[],errors:[],external:0};
(async()=>{
 const browser=await chromium.launch({headless:true,executablePath:process.env.LOCALAPPDATA+"/ms-playwright/chromium-1259/chrome-win64/chrome.exe"});
 try{
  async function login(letter){
    const context=await browser.newContext({viewport:{width:1280,height:950}});
    const p=await context.newPage();
    p.setDefaultTimeout(45000);
    p.on("pageerror",e=>log.errors.push(e.name));
    p.on("console",m=>{
      if(m.type()==="error" && ![401,404,409,410].some(code=>m.text().includes(String(code))))log.errors.push("console");
    });
    await context.route("**/*",r=>{
      if(r.request().url().startsWith(base+"/"))return r.continue();
      log.external++;
      return r.abort();
    });
    await p.goto(base+"/sign-in");
    await p.fill("#email",letter+"@example.org");
    await p.fill("#password","synthetic fixture");
    await p.press("#password","Enter");
    await p.waitForURL(base+"/dashboard");
    await p.click("a[href='/reports']");
    await p.waitForSelector("#doc-title");
    return p;
  }
  const p=await login("a");
  async function upload(buffer,ext="pdf",mimeType="application/pdf"){
    await p.setInputFiles("#doc-file",{name:"F".repeat(110)+"."+ext,mimeType,buffer});
    await p.check("#doc-ack");
    const response=p.waitForResponse(r=>r.url()===api+"/content");
    await p.click("#doc-upload");
    const r=await response;
    assert.equal(r.status(),201);
    await p.getByText("Extract Text",{exact:true}).waitFor();
    return (await r.json()).id;
  }
  const view=p.getByText("View Extracted Text",{exact:true});
  const extract=p.getByText("Extract Text",{exact:true});
  const ready=()=>p.waitForFunction(()=>document.querySelector("#doc-method").textContent.length>0);
  async function read(label){
    const t=performance.now();
    await extract.click();
    await view.waitFor();
    log.ms[label]=Math.round(performance.now()-t);
    await view.click();
    await ready();
  }
  async function remove(){
    p.once("dialog",d=>d.accept());
    const t=performance.now();
    await p.click("#doc-delete");
    await p.waitForFunction(()=>document.querySelector("#doc-list").innerText.includes("No temporary"));
    log.ms.remove=Math.round(performance.now()-t);
    assert.equal(await p.innerText("#doc-raw"),"");
  }
  const headers=id=>({"X-Document":id,"X-Page":"1"});
  if(mode==="expire-reader"){
    const id=await upload(png,"png","image/png");
    await read("image");
    await p.waitForSelector("#doc-viewer",{state:"hidden"});
    assert.equal(await p.textContent("#doc-raw"),"");
    assert.ok([404,410].includes((await p.request.get(api+"/page",{headers:headers(id)})).status()));
    log.expired=true;
  }else{
    const id=await upload(mixed);
    await read("mixed");
    assert.ok((await p.textContent("#doc-raw")).includes("1.2"));
    assert.ok((await p.textContent("#doc-warnings")).includes("decimal"));
    await p.focus("#doc-next");
    await p.keyboard.press("Enter");
    await ready();
    assert.ok((await p.textContent("#doc-raw")).includes("<b>"));
    assert.equal(await p.locator("#doc-raw *").count(),0);
    for(let n=3;n<=5;n++){
      await p.click("#doc-next");
      await ready();
      if(n===3)assert.ok((await p.textContent("#doc-method")).includes("Blank"));
      if(n===4)assert.ok(await p.isVisible("#doc-alt"));
      if(n===5)assert.ok((await p.textContent("#doc-method")).includes("OCR"));
    }
    await p.keyboard.press("Escape");
    await p.reload();
    await view.waitFor();
    const other=await login("b");
    const h={...headers(id),"X-CSRF-Token":await other.getAttribute("meta[name=csrf-token]","content")};
    assert.equal((await other.request.get(api+"/page",{headers:h})).status(),404);
    assert.equal((await other.request.post(api+"/extract",{headers:h})).status(),404);
    assert.equal((await other.request.post(api+"/cancel",{headers:h})).status(),404);
    await other.close();
    log.isolated=true;
    for(const width of [320,390,768,1280,1600])for(const theme of ["light","dark"]){
      await p.setViewportSize({width,height:940});
      if(await p.evaluate(()=>document.documentElement.classList.contains("dark"))!==(theme==="dark"))
        await p.click("[data-theme]");
      await view.click();
      await ready();
      const fits=await p.evaluate(()=>[...document.querySelectorAll("html,main,.documents,#doc-viewer,#doc-raw")].every(e=>e.scrollWidth<=e.clientWidth+1));
      assert.ok(fits);
      log.layouts.push([width,theme]);
      await p.screenshot({path:__dirname+"/screens/reader-"+width+"-"+theme+".png",mask:[p.locator("#doc-raw")],maskColor:"#65758b",animations:"disabled"});
      await p.click("#doc-close");
    }
    await view.click();
    await ready();
    await remove();
    assert.equal((await p.request.get(api+"/page",{headers:headers(id)})).status(),404);
    await p.setViewportSize({width:390,height:860});
    for(const [buf,ext,type] of [[png,"png","image/png"],[jpeg,"jpg","image/jpeg"]]){
      await upload(buf,ext,type);
      await read(ext);
      assert.ok((await p.textContent("#doc-method")).includes("OCR"));
      assert.ok((await p.textContent("#doc-raw")).includes("1.2"));
      await remove();
    }
    await upload(small,"jpg","image/jpeg");
    await read("small");
    const original=await p.textContent("#doc-raw");
    assert.ok(original.includes("-25"));
    assert.ok((await p.innerText("#doc-warnings")).includes("Numeric disagreement"));
    assert.ok((await p.innerText("#doc-warnings")).includes("Missing unit"));
    assert.ok((await p.innerText("#doc-compare")).includes("-2.5"));
    assert.ok(await p.locator("#doc-raw mark").count());
    assert.ok(await p.locator("#doc-crop").evaluate(c=>c.width>0&&c.width<=440));
    for(const [width,dark] of [[390,true],[1280,false]]) {
      await p.setViewportSize({width,height:940});
      await p.evaluate(flag=>document.documentElement.classList.toggle("dark",flag),dark);
      await p.locator("#doc-review").scrollIntoViewIfNeeded();
      assert.ok(await p.locator("#doc-viewer").evaluate(el=>el.scrollWidth<=el.clientWidth+1));
      await p.screenshot({path:__dirname+"/screens/conflict-"+width+".png",
        mask:["raw","compare","crop"].map(id=>p.locator("#doc-"+id)),animations:"disabled"});
    }
    await p.fill("#doc-note","synthetic edit");
    await p.click("#doc-record");
    assert.ok((await p.innerText("#doc-correction")).includes("Unverified"));
    assert.equal(await p.textContent("#doc-raw"),original);
    await remove();
    assert.equal(await p.textContent("#doc-correction"),"");
    log.review=true;
    await upload(missing);
    await read("unreadable");
    assert.ok((await p.innerText("#doc-warnings")).includes("Unreadable"));
    await remove();
    await upload(empty,"png","image/png");
    await read("blankImage");
    assert.ok((await p.innerText("#doc-warnings")).includes("no readable text"));
    await remove();
    await upload(long);
    await read("long");
    assert.ok(await p.locator("#doc-raw").evaluate(e=>e.scrollHeight>e.clientHeight && e.scrollWidth<=e.clientWidth+1));
    await remove();
    const pending=await upload(scan);
    const chat=await p.context().newPage();
    await chat.goto(base+"/");
    await chat.waitForSelector("#new:enabled",{state:"attached"});
    assert.ok((await chat.content()).includes("External AI off"));
    await extract.click();
    const cancel=p.getByText("Cancel extraction",{exact:true});
    await cancel.waitFor();
    const t=performance.now();
    await chat.click("[data-prompt]:nth-child(2)");
    await chat.waitForSelector(".reply");
    log.ms.chat=Math.round(performance.now()-t);
    const begin=performance.now();
    await cancel.click();
    await p.getByText("Retry extraction",{exact:true}).waitFor();
    log.ms.cancel=Math.round(performance.now()-begin);
    await chat.close();
    await p.getByText("Retry extraction",{exact:true}).click();
    await view.click();
    await ready();
    assert.ok((await p.textContent("#doc-method")).includes("OCR"));
    await p.click("#doc-close");
    await p.goto(base+"/settings");
    await p.click("form[action='/logout'] button");
    await p.waitForURL(base+"/sign-in");
    assert.equal((await p.request.get(api+"/page",{headers:headers(pending)})).status(),401);
    log.logout=true;
  }
  assert.equal(log.external,0);
  assert.deepEqual(log.errors,[]);
  fs.writeFileSync(__dirname+"/"+mode+".json",JSON.stringify(log,null,2)+"\n");
  console.log("PASS",mode,log.ms);
 }finally{await browser.close();}
})().catch(e=>{console.error(e.name,e.stack.split("\n").filter(l=>l.includes("reader.cjs")).slice(-3));process.exitCode=1;});
