const {chromium}=require("../.venv/browser/node_modules/playwright-core");
const assert=require("node:assert/strict"),fs=require("node:fs");
const port=process.argv[2],base="http://127.0.0.1:"+port,out="docs/phase7/";
assert.ok(/^\d+$/.test(port)&&port!=="5000");
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.LOCALAPPDATA+"/ms-playwright/chromium-1259/chrome-win64/chrome.exe"});
 try{
 const p=await browser.newPage({hasTouch:true});
 p.setDefaultTimeout(4500);
 const log={layouts:[],errors:[],tiles:0,searchMs:[]};
 p.on("pageerror",e=>{console.log(e.stack);log.errors.push(e.message)});
 await p.route("https://tile.openstreetmap.org/**",r=>{log.tiles++;return r.abort()});
 await p.goto(base+"/emergency");
 assert.ok((await p.innerText("body")).includes("112"));
 await p.goto(base+"/sign-in");
 await p.fill("#email","a@example.org");await p.fill("#password","synthetic fixture");await p.press("#password","Enter");await p.waitForURL(base+"/dashboard");
 await p.goto(base+"/");
 await p.click('a[href="/care?kind=clinic"]');
 await p.waitForURL(base+"/care?kind=clinic");
 assert.equal(await p.inputValue("#kind"),"medical_clinic");
 const click=s=>p.click("#"+s),wait=()=>p.waitForSelector("#pick-0");
 let tick=Date.now();await click("locate");
 await p.waitForFunction(()=>document.querySelector("#care-results").innerText.includes("denied"));
 log.denialMs=Date.now()-tick;
 for(const theme of ["light","warm","dark","midnight","system"]){
   await p.evaluate(t=>localStorage.setItem("display-theme",t),theme);
   await p.reload();
   const t=Date.now();
   await p.click("#care-search button.primary");await wait();
   log.searchMs.push(Date.now()-t);
   if(!log.layouts.length)assert.equal(log.tiles,0);
   tick=Date.now();await click("show-map");await p.waitForSelector(".care-pin");
   log.markerMs=Date.now()-tick;
   await p.waitForSelector("#retry-map");
   log.fallbackMs=Date.now()-tick;
   tick=Date.now();
   await p.press(".care-pin","Enter");
   await p.waitForSelector("#detail-0");
   log.selectionMs=Date.now()-tick;
   assert.equal(await p.locator(".chosen").count(),1);
   assert.ok((await p.locator("#detail-0 a").first().getAttribute("href")).startsWith("https://www.openstreetmap.org/directions?to="));
   for(const width of [1440,1024,768,390,320]){
     await p.setViewportSize({width,height:900});
     await p.waitForTimeout(140);
     const excess=await p.evaluate(()=>document.documentElement.scrollWidth-innerWidth);
     log.layouts.push({theme,width,excess});
     if([1440,390].includes(width)&&["light","dark"].includes(theme)){
       await p.evaluate(w=>document.querySelector(w===390?"#map-pane":"#sorting").scrollIntoView(),width);
       await p.waitForTimeout(450);
       await p.screenshot({path:out+theme+width+".png"});
     }
   }
   tick=Date.now();
   await p.locator("#pick-9").scrollIntoViewIfNeeded();
   log.scrollToLastMs=Date.now()-tick;
   await click("close-map");
 }
 await p.setViewportSize({width:1360,height:900});
 await click("next-page");await p.waitForSelector("#pick-0");
 const name=await p.innerText("#pick-0 strong");
 await p.fill("#facility-query",name);
 await p.waitForTimeout(650);await wait();
 assert.equal(await p.innerText("#pick-0 strong"),name);
 await p.fill("#facility-query","nonexistent999999");
 await p.waitForSelector("text=No matching facilities",{state:"visible"});
 await click("clear-care");
 await p.context().grantPermissions(["geolocation"]);
 await p.context().setGeolocation({latitude:12.97,longitude:77.59});
 tick=Date.now();await click("locate");await wait();log.nearbyMs=Date.now()-tick;
 await p.selectOption("#radius","2");await wait();
 assert.equal(await p.inputValue("#sort"),"distance");
 await p.tap("#show-map");await p.waitForSelector("#retry-map");
 await click("retry-map");await p.waitForSelector("#retry-map");
 await p.click(".leaflet-control-zoom-in");await p.press("#care-map","ArrowLeft");await click("fit-map");
 await p.tap(".care-pin");await p.waitForSelector(".chosen");
 await click("fit-map");await click("reset-map");await p.selectOption("#radius","10");await wait();await click("search-centre");await wait();
 await click("clear-care");
 await p.fill("#area","London");await p.click("#care-search button.primary");await p.waitForSelector("text=Outside coverage");
 await p.locator("#pin-entry summary").click();await p.fill("#lat","99");await click("use-pin");
 await p.waitForSelector("text=Enter valid latitude");
 await p.fill("#lat","12.97");await p.fill("#lon","77.59");await click("use-pin");await wait();
 const second=await browser.newPage();
 await second.goto(base+"/sign-in");
 await second.fill("#email","b@example.org");await second.fill("#password","synthetic fixture");
 await second.press("#password","Enter");await second.waitForURL(base+"/dashboard");
 await second.goto(base+"/care");
 assert.equal(await second.locator("#care-results article").count(),0);
 assert.equal(await second.inputValue("#lat"),"");
 log.isolated=true;
 log.concurrent=await p.evaluate(async()=>{
   const id=(await post("new",{})).id,start=performance.now();
   const [chat,care]=await Promise.all([post("chat",{conversation:id,turn:0,message:"I have chest pain and cannot breathe",id:crypto.randomUUID()}),post("care",{location:{area:"Bengaluru"},kind:"hospital"})]);
   return {ms:Math.round(performance.now()-start),level:chat.level,results:care.places.length};
 });
 console.log(log.concurrent);
 assert.equal(log.concurrent.level,"emergency");
 await p.route("**/api/care",r=>r.abort(),{times:1});
 await p.click("#care-search button.primary");await p.click("#care-results button:has-text('Retry')");await wait();
 await p.evaluate(()=>window.post=async()=>({places:[{name:"<img src=x>",address:"<script>",latitude:12.97,longitude:77.59}]}));
 await p.click("#care-search button.primary");await wait();await click("pick-0");
 assert.equal(await p.locator("#care-results img,#care-results script").count(),0);
 assert.ok((await p.innerText("#detail-0")).includes("Phone unavailable"));
 console.log(log.layouts.filter(x=>x.excess),log.errors,log.tiles);
 fs.writeFileSync(out+"browser.json",JSON.stringify(log,null,2)+"\n");
 assert.ok(log.tiles>0&&!log.errors.length&&!log.layouts.some(x=>x.excess));
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
