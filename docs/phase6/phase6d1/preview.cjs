  await upload(png,"png","image/png");
  await read("image");
  await p.click("#doc-results");
  await p.getByText("Generate candidates").click();
  await p.waitForSelector("#lab-count");
  await p.getByText("Inspect",{exact:true}).first().click();
  assert.ok(await p.isDisabled("#lab-panel button:has-text('Confirm source review')"));
  if(mode==="reader"){
    await p.waitForSelector("#lab-panel canvas");
    for(const width of [390,1280]){
      await p.setViewportSize({width,height:940});
      await p.evaluate(d=>document.documentElement.classList.toggle("dark",d),width===390);
      await p.locator("#lab-panel").evaluate(el=>el.scrollIntoView());
      await p.screenshot({path:__dirname+"/screens/fictional-ocr-"+width+".png"});
    }
    await remove();
  }else{
    await p.waitForSelector("#doc-viewer",{state:"hidden"});
    assert.equal(await p.locator("#doc-labs canvas").count(),0);
  }
  assert.equal(log.external,0);
  assert.deepEqual(log.errors,[]);
  console.log("PASS OCR preview",mode);
 }finally{await browser.close();}
})().catch(e=>{console.error(e.name);process.exitCode=1;});
