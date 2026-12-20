const fs=require("node:fs");
const {chromium}=require("../../.venv/browser/node_modules/playwright-core");
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.LOCALAPPDATA+"/ms-playwright/chromium-1259/chrome-win64/chrome.exe"});
 try{
 const pages=process.argv.slice(2);
 const page=await browser.newPage({viewport:{width:960,height:pages.length*340}});
 const tiles=pages.flatMap(n=>["light","dark"].map(t=>{
 const file=__dirname+"/screens/"+n+"-1280-"+t+".png";
 return '<img width="480" src="data:image/png;base64,'+fs.readFileSync(file).toString("base64")+'">';
 }));
 await page.setContent('<body style="margin:0;display:grid;grid-template-columns:1fr 1fr">'+tiles.join(""));
 await page.screenshot({path:__dirname+"/screens/review-"+pages[0]+".png"});
 }finally{await browser.close()}
})();
