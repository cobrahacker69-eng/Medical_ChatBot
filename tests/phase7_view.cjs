/* One optional,  Bengaluru view. No crawling or tile retries. */
const {chromium}=require("../.venv/browser/node_modules/playwright-core");
const fs=require("node:fs");
(async()=>{
 const b=await chromium.launch({executablePath:process.env.LOCALAPPDATA+"/ms-playwright/chromium-1259/chrome-win64/chrome.exe"});
 try{
 const p=await b.newPage({viewport:{width:1360,height:920}});
 p.setDefaultTimeout(12000);
 const result={responses:[],failures:[],errors:[]};
 p.on("pageerror",e=>result.errors.push(e.name));
 p.on("response",r=>{if(r.url().startsWith("https://tile.openstreetmap.org/"))result.responses.push(r.status())});
 p.on("requestfailed",r=>{if(r.url().startsWith("https://tile.openstreetmap.org/"))result.failures.push(r.failure().errorText)});
 await p.goto("http://127.0.0.1:5000/care");
 await p.click("#care-search button.primary");await p.click("#pick-0");await p.click("#show-map");
 await p.waitForFunction(()=>/ready|unavailable/.test(document.getElementById("map-status").textContent));
 result.status=await p.innerText("#map-status");
 await p.waitForTimeout(500);
 console.log(result);
 fs.writeFileSync("docs/phase7/live.json",JSON.stringify(result,null,2)+"\n");
 await p.screenshot({path:"docs/phase7/local.png"});
 }finally{await b.close()}
})();
