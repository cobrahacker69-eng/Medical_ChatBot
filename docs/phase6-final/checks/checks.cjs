    async function checkLabReview() {
    const click=label=>p.getByRole("button",{name:label,exact:true}).click();
    const labs=async()=>{
      await p.click("#doc-results");
      await p.waitForSelector("#doc-labs button");
    };
    const inspect=async name=>{
      await p.locator("#doc-labs tbody tr").filter({hasText:name}).first().getByText("Inspect").click();
    };
    const timed=async(label,fn)=>{
      const begin=performance.now();
      await fn();
      (log[label]??=[]).push(Math.round(performance.now()-begin));
    };
    await labs();
    await timed("generation",async()=>{await click("Generate candidates");await p.waitForSelector("#lab-count");});

    await click("Show unresolved");
    await click("Show all results");
    await inspect("Mismatch");
    assert.ok((await p.innerText("#lab-panel")).includes("Ambiguous row"));
    assert.ok(await p.getByText("Confirm source review").isDisabled());
    await inspect("Unknown");
    assert.ok((await p.innerText("#lab-panel")).includes("Missing unit"));
    assert.ok(await p.getByText("Confirm source review").isDisabled());
    await inspect("ALT");
    assert.ok((await p.innerText("#lab-panel")).includes("Ambiguous row"));
    await click("Reject row");
    await p.waitForFunction(()=>document.querySelector("#lab-count")?.textContent.includes("1 rejected"));
    for(const val of ["12.51","12.52"]){
      await inspect("Hb");
      await p.fill("#lab-value",val);
      await timed("correction",async()=>{await click("Save correction");await p.locator("#doc-labs tbody").getByText(val).waitFor();});
    }
    await inspect("Hb");
    assert.ok((await p.innerText("#lab-panel")).includes("12.50"));
    p.once("dialog",d=>d.accept());
    assert.ok(await p.getByText("Confirm source review").isDisabled());
    await click("I compared this row with the original");
    await p.waitForFunction(()=>document.querySelector("#doc-labs tbody")?.innerText.includes("source acknowledged"));
    await inspect("Hb");
    p.once("dialog",d=>d.accept());
    await click("Confirm source review");
    await p.waitForFunction(()=>document.querySelector("#lab-count")?.textContent.includes("1 reviewed"));
    await p.fill('input[type="search"]',"Hb");
    await p.selectOption('#doc-labs select',{label:"Blood count"});
    assert.equal(await p.locator("#doc-labs tbody tr:visible").count(),1);
    await click("Add manual result");
    for(const [k,v] of Object.entries({name:"Hb",value:"11.40",unit:"g/dL",page:"1"})) await p.fill("#lab-"+k,v);
    await click("Save manual entry");
    await inspect("11.40");
    p.once("dialog",d=>d.accept());
    await click("I compared this row with the original");
    await p.waitForFunction(()=>document.querySelector("#doc-labs tbody")?.innerText.includes("source acknowledged"));
    await inspect("11.40");
    p.once("dialog",d=>d.accept());
    await click("Confirm source review");
    await p.waitForFunction(()=>document.querySelector("#lab-count")?.textContent.includes("2 reviewed"));
    await click("Add manual result");
    for(const [k,v] of Object.entries({name:"Synthetic",value:"-2.0",unit:"mg/L",page:"1"})) await p.fill("#lab-"+k,v);
    await click("Save manual entry");
    await p.locator("#doc-labs tbody").getByText("Synthetic").waitFor();
    for(const width of [320,390,768,1280,1600])for(const dark of [false,true]){
      await p.setViewportSize({width,height:940});
      await p.evaluate(flag=>document.documentElement.classList.toggle("dark",flag),dark);
      await timed("render",()=>inspect("Hb"));
      assert.ok(await p.evaluate(()=>["#doc-viewer","#doc-labs","#lab-panel"].every(k=>{
        const el=document.querySelector(k);return el.scrollWidth<=el.clientWidth+1;
      })));
      await p.screenshot({path:__dirname+"/screens/lab-"+width+"-"+dark+".png",animations:"disabled",
        mask:[p.locator("#lab-panel pre"),p.locator("#lab-panel input"),p.locator("#doc-labs tbody")]});
    }
    console.log("opening source");
    await click("Inspect source page");
    await ready();
    assert.ok((await p.textContent("#doc-raw")).includes("12.50"));
    await p.click("#doc-close");
    await p.fill("#doc-filter","no-such-file");
    assert.equal(await p.locator("#doc-list .doc-item:visible").count(),0);
    await p.fill("#doc-filter","pdf");
    assert.equal(await p.locator("#doc-list .doc-item:visible").count(),1);
    await p.selectOption("#doc-format","image");
    assert.equal(await p.locator("#doc-list .doc-item:visible").count(),0);
    await p.click("#doc-clear");
    await p.fill("#doc-date","2000-01-01");
    assert.equal(await p.locator("#doc-list .doc-item:visible").count(),0);
    await p.click("#doc-clear");
    assert.ok(await p.locator("#doc-list .doc-item:visible").count());
    console.log("comparison");
    await p.click("#compare-open");
    await p.waitForSelector(".study-cards input");
    assert.equal(await p.locator(".study-cards article").count(),2);
    assert.equal(await p.locator(".study-scale").count(),1);
    await p.locator(".study-cards input").first().fill("2026-01-05");
    await p.locator(".study-cards input").last().fill("2026-02-01");
    await p.locator(".study-plot button").first().focus();
    await p.keyboard.press("ArrowRight");
    assert.ok(await p.locator(".study-plot button").last().evaluate(el=>el===document.activeElement));
    assert.ok((await p.innerText("#comparison [role=status]")).includes("11.40"));
    for(const [width,dark] of [[1280,false],[390,true]]){
      await p.setViewportSize({width,height:940});
      await p.evaluate(flag=>document.documentElement.classList.toggle("dark",flag),dark);
      await p.locator("#compare-view").evaluate(el=>{el.scrollTop=0;});
      assert.ok(await p.locator("#compare-view").evaluate(el=>el.scrollWidth<=el.clientWidth+1));
      await p.screenshot({path:__dirname+"/screens/compare-"+width+".png"});
    }
    await p.keyboard.press("Escape");
    await p.click("#open-guide");
    await p.selectOption("#guide-topic","2");
    await p.locator("#lab-guide section:visible summary").click();
    assert.ok((await p.innerText("#lab-guide")).includes("average glucose"));
    await p.screenshot({path:__dirname+"/screens/guide-mobile.png"});
    await p.click("#continue-guide");
    await p.waitForSelector("#lab-guide[open]");
    assert.equal(await p.inputValue("#guide-topic"),"2");
    await p.keyboard.press("Escape");
    await p.goto(base+"/reports");
    log.comparison=log.education=true;
    console.log("reloading");
    await p.reload();
    await view.click();
    await ready();
    await labs();
    assert.ok((await p.innerText("#doc-labs")).includes("12.52"));
    for(let i=0;i<3;i++) await timed("preview",async()=>{await inspect("Hb");await click("Inspect source page");await ready();await p.click("#doc-source");await p.waitForSelector("#doc-sheet");await labs();});
    p.once("dialog",d=>d.accept());
    await click("Clear results");
    await p.getByText("Generate candidates").waitFor();
    await p.click("#doc-text");
    await ready();
    while(!(await p.isDisabled("#doc-prev"))){await p.click("#doc-prev");await ready();}
    log.labs=true;
    }
