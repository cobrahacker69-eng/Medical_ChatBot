  await p.waitForFunction(()=>document.querySelector("#doc-list").innerText.includes("No temporary"));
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
      await p.locator(".field-proof").evaluate(el=>el.scrollIntoView());
      await p.screenshot({path:__dirname+"/screens/fictional-ocr-"+width+".png"});
    }
    for(const key of ["result","unit"]){
      await p.getByText("Inspect "+key+" region",{exact:true}).click();
      await p.waitForSelector("#doc-sheet");
      assert.ok((await p.innerText("#doc-image-status")).includes("Native detail"));
      await p.click("#doc-results");
      await p.getByText("Inspect",{exact:true}).first().click();
    }
    await p.getByText("Inspect source page").click();
    await ready();
    for(const view of ["source","processed"]){
      await p.click("#doc-"+view);
      await p.waitForSelector("#doc-sheet");
      await p.click("#doc-plus");
      await p.click("#doc-turn");
      await p.click("#doc-fit");
      assert.ok(await p.locator("#doc-sheet").evaluate(e=>e.width>0));
      for(const width of [390,1280]){
        await p.setViewportSize({width,height:940});
        await p.click("#doc-fit");
        await p.locator("#doc-inspector").evaluate(el=>el.scrollIntoView());
        await p.screenshot({path:__dirname+"/screens/"+view+"-"+width+".png"});
      }
    }
    await p.click("#doc-detail");
    await p.waitForSelector("#doc-sheet");
    assert.ok(await p.locator("#doc-sheet").evaluate(e=>e.width<=510 && e.height<=510));
    await remove();
  }else{
    await p.waitForSelector("#doc-viewer",{state:"hidden"});
    assert.equal(await p.locator("#doc-labs canvas").count(),0);
  }
  assert.equal(log.external,0);
  assert.deepEqual(log.errors,[]);
  console.log("PASS OCR preview",mode);
 }finally{await browser.close();}
})().catch(e=>{console.error(e.name,e.stack.split("\n").filter(l=>l.includes("browser.cjs")).slice(-3));process.exitCode=1;});
