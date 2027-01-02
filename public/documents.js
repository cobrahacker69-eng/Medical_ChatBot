(() => {
  "use strict";
  const get = key => document.getElementById("doc-" + key);
  const input = get("file"), drop = get("drop"), ack = get("ack"), list = get("list");
  const upload = get("upload"), cancel = get("cancel"), progress = get("progress");
  const api = "/api/documents";
  const csrf = document.querySelector("[name=csrf-token]").content;
  const headers = id => ({"X-CSRF-Token":csrf, ...(id ? {"X-Document":id} : {})});
  const size = n => n < 1024 ? n + " bytes" : (n/1024).toFixed(1) + " KiB";
  let file, task, timer, revision = 0;

  const categoryFor=name=>{
    const option=[...document.getElementById("guide-topic").options].find(o=>
      o.dataset.tests.toLowerCase().split("|").includes(name.trim().toLowerCase()));
    return option?option.text.split(" · ")[0]:"Other";
  };
  const compare=document.getElementById("compare-view");
  const output=document.getElementById("comparison");
  let compareVersion=0, purge;
  compare.onclose=()=>{
    compareVersion++;
    clearTimeout(purge);
    output.replaceChildren();
  };
  document.addEventListener("visibilitychange",()=>{if(document.hidden)compare.close();});
  window.addEventListener("pagehide",()=>compare.close());
  document.getElementById("compare-open").onclick=async()=>{
    const current=++compareVersion;
    const start=performance.now();
    compare.showModal();
    output.textContent="Checking reviewed rows…";
    try{
      const result=await request("/comparison");
      if(!compare.open || compareVersion!==current)return;
      const remaining=result.seconds*1000-(performance.now()-start);
      if(remaining<=0){compare.close();return;}
      purge=setTimeout(()=>compare.close(),remaining);
      window.showComparison(output,result.items,categoryFor);
    }catch{
      output.textContent="Comparison unavailable. Check sign-in and reopen.";
    }
  };

  function status(message, failed=false) {
    get("status").textContent = message;
    get("status").classList.toggle("error",failed);
  }
  function controls() {
    upload.setAttribute("aria-busy",String(!!task));
    upload.disabled = !!task || !file || !ack.checked;
    get("browse").disabled = ack.disabled = !!task;
    cancel.hidden = !file && !task;
    cancel.disabled = !!task?.cancelled;
    get("choice").hidden = !file;
    get("choice").textContent = file ? file.name.replace(/[\p{Cc}\p{Cf}]/gu,"").slice(0,120) + " · " + size(file.size) : "";
  }
  function choose(files) {
    if (task) return;
    const candidate = files.length === 1 && files[0];
    input.value = "";
    file = null;
    if (!candidate || !candidate.size) status("Choose one nonempty file.",true);
    else if (candidate.size > 5242880) status("File too large. Choose up to 5 MiB.",true);
    else if (!["image/png","image/jpeg","application/pdf"].includes(candidate.type))
      status("Choose a PDF, PNG or JPEG.",true);
    else {
      file = candidate;
      status(ack.checked ? "Ready to upload" : "Review and acknowledge temporary use.");
    }
    controls();
  }
  async function request(path="", id, data, page) {
    const options = {method:page || (["/labs","/comparison"].includes(path) && !data) ? "GET" : path || data ? "POST":"GET", headers:headers(id), cache:"no-store",
      signal:AbortSignal.timeout(45000)};
    if (page) options.headers["X-Page"] = String(page);
    if (data) {
      options.headers["Content-Type"] = "application/json";
      options.body = JSON.stringify(data);
    }
    const response = await fetch(api+path,options);
    const result = await response.json();
    if (response.status===401) closeViewer();
    if (!response.ok) throw new Error(result.error || "Refresh and try again.");
    return result;
  }
  const remove = id => request("/delete",id);
  const viewer = get("viewer");
  const labels = {waiting:"Waiting for extraction", extracting:"Extracting…", cancelled:"Extraction cancelled",
    failed:"Extraction failed", partial:"Partially extracted · Review required", review_required:"Review required",
    ocr_required:"OCR required · Unavailable", blank:"Blank page", unreadable:"Unreadable",
    text_extracted:"Text extracted"};
  let viewing, version=0, expiry;
  function showReview(page) {
    const info = page.review;
    if (!info?.preview) return;
    paintPreview(get("crop"),info.preview);
    get("review").hidden=false;
    showTokens(page, info);
  }
  function paintPreview(canvas,[width,height,encoded]) {
    canvas.width = width;
    canvas.height = height;
    const ctx = canvas.getContext("2d");
    const image = ctx.createImageData(width,height);
    const pixels = atob(encoded);
    for (let i=0;i<pixels.length;i++) {
      image.data.fill(pixels.charCodeAt(i),4*i,4*i+3);
      image.data[4*i+3]=255;
    }
    ctx.putImageData(image,0,0);
  }
  function showTokens(page,info) {
    get("compare").textContent="OCR region · "+info.primary_line+
      (info.second_reading ? "  /  Second reading · "+info.second_reading : "");
    const target=get(page.alternate_ocr?"ocr":"raw");
    const raw=target.textContent;
    const low=new Set(info.words.filter(w=>w[8]<80).map(w=>w[9]));
    const fragment=document.createDocumentFragment();
    let count=0;
    for(const part of raw.split(/(\s+)/)) {
      if(count<150 && (low.has(part)||/[0-9%/µμ<>]/.test(part))) {
        const tag=document.createElement("mark");
        tag.textContent=part;
        fragment.append(tag);
        count++;
      } else fragment.append(part);
    }
    target.replaceChildren(fragment);
  }
  get("record").onclick=()=>{
    const note=get("note").value.trim();
    get("correction").textContent=note ?
      "User correction recorded for page "+get("number").textContent+
      " · "+note+" · Unverified. Original unchanged." : "Enter a correction first.";
    get("note").value="";
  };
  const labs=get("labs");
  let currentPage=1;
  let bitmap, generation=0, quarter=0, scale=1, selected, processed=false, capture, tile=false;
  const sheet=get("sheet");
  function releaseImage(){
    generation++;
    bitmap?.close();
    bitmap=null;
    sheet.width=sheet.height=0;
    get("inspector").hidden=true;
    get("image-status").textContent="";
  }
  function drawPage(fit=false){
    if(!bitmap)return;
    sheet.width=quarter%2?bitmap.height:bitmap.width;
    sheet.height=quarter%2?bitmap.width:bitmap.height;
    const ctx=sheet.getContext("2d");
    ctx.translate(sheet.width/2,sheet.height/2);
    ctx.rotate(quarter*Math.PI/2);
    ctx.translate(-bitmap.width/2,-bitmap.height/2);
    ctx.drawImage(bitmap,0,0);
    const boxes=selected?.boxes||[];
    const polygons=selected?.evidence?.source_polygons;
    const pinpoint=!tile && boxes.length && !selected.association_uncertain && capture?.width && (processed || polygons?.length);
    if(pinpoint && !processed){
      ctx.strokeStyle="#ba4800";ctx.lineWidth=2;
      for(const polygon of polygons){
        ctx.beginPath();
        polygon.forEach(([x,y],i)=>ctx[i?"lineTo":"moveTo"](x*bitmap.width,y*bitmap.height));
        ctx.closePath();ctx.stroke();
      }
    }else if(pinpoint){
      ctx.scale(bitmap.width/capture.width,bitmap.height/capture.height);
      ctx.strokeStyle="#ba4800";ctx.lineWidth=2;
      for(const [x,y,w,h] of boxes)ctx.strokeRect(x-2,y-2,w+4,h+4);
    }
    if(fit) scale=Math.min(get("pan").clientWidth/sheet.width,innerHeight*.5/sheet.height);
    sheet.style.width=Math.round(sheet.width*scale)+"px";
    get("image-status").textContent=(processed?"Processed image":"Original page · grayscale rendering")+
      (tile?" · Native detail. Select a page view to return.":" · Overview. Pan and choose native detail for small print.")+" · "+bitmap.width+" × "+bitmap.height+" px · "+quarter*90+"° view. "+
      (pinpoint?"Orange outlines show estimated OCR positions.":"Exact highlighting unavailable.")+
      " Check your original file for fine detail.";
  }
  async function inspectPage(useProcessed,point=""){
    releaseImage();
    const ticket=generation;
    get("image-status").textContent="Rendering page locally…";
    try{
      const response=await fetch(api+"/preview",{headers:{...headers(viewing.id),"X-Page":String(currentPage),
        "X-Point":point,"X-View":useProcessed?"processed":"source"},cache:"no-store",signal:AbortSignal.timeout(35000)});
      if(!response.ok)throw new Error();
      const img=await createImageBitmap(await response.blob());
      if(ticket!==generation || !viewer.open){img.close();return;}
      bitmap=img;quarter=0;processed=useProcessed;tile=!!point;
      get("detail").disabled=tile;
      get("inspector").hidden=false;
      drawPage(true);
    }catch{
      if(ticket===generation)get("image-status").textContent="Preview unavailable. Retry or check the original file.";
    }
  }
  get("detail").onclick=()=>{
    if(!bitmap || tile)return;
    const area=get("pan").getBoundingClientRect(), rect=sheet.getBoundingClientRect();
    let u=(area.left+area.width/2-rect.left)/rect.width;
    let v=(area.top+area.height/2-rect.top)/rect.height;
    for(let i=0;i<quarter;i++) [u,v]=[v,1-u];
    const coord=n=>Math.min(9999,Math.max(0,Math.round(n*10000)));
    inspectPage(processed,coord(u)+"-"+coord(v));
  };
  get("source").onclick=()=>inspectPage(false);
  get("processed").onclick=()=>inspectPage(true);
  get("plus").onclick=()=>{scale=Math.min(5,scale*1.4);drawPage();};
  get("minus").onclick=()=>{scale=Math.max(.04,scale/1.4);drawPage();};
  get("native").onclick=()=>{scale=1;drawPage();};
  get("fit").onclick=()=>drawPage(true);
  get("turn").onclick=()=>{quarter=(quarter+1)%4;drawPage(true);};
  function switchView(active) {
    releaseImage();
    selected=null;
    labs.hidden=!active;
    get("reading").hidden=active;
    get("copy").hidden=active;
    get("text").setAttribute("aria-pressed",String(!active));
    get("results").setAttribute("aria-pressed",String(active));
    labs.replaceChildren();
  }
  get("text").onclick=()=>showPage(currentPage);
  get("results").onclick=()=>labRequest();
  async function labRequest(action="",id="",fields={},revision=0) {
    if (!viewing) return;
    const ticket=++version;
    switchView(true);
    labs.setAttribute("aria-busy","true");
    labs.textContent=action==="generate"?"Matching measurements to source rows…":"Loading results…";
    try {
      const response=await request("/labs",viewing.id,action?{action,id,fields,revision}:null);
      if(ticket!==version || !viewer.open) return;
      renderLabs(response);
    } catch(error) {
      if(ticket!==version) return;
      labs.textContent=error.message+" Select Lab results to reload.";
    } finally {
      if(ticket===version)labs.removeAttribute("aria-busy");
    }
  }
  function renderLabs(data) {
    labs.replaceChildren();
    const add=(parent,tag,text="")=>{
      const node=document.createElement(tag);
      node.textContent=text;
      parent.append(node);
      return node;
    };
    const button=(parent,label,fn)=>{
      const b=add(parent,"button",label);
      b.type="button";
      b.onclick=fn;
      return b;
    };
    const send=(action,id="",fields={})=>labRequest(action,id,fields,data.revision);
    const rows=data.items;
    add(labs,"h3","Temporary lab results");
    add(labs,"p","Compare each row with its source. Confirmation records your review only. No clinical interpretation.");
    if(!data.generated){
      button(labs,"Generate candidates",()=>send("generate"));
      return;
    }
    const count=state=>rows.filter(r=>r.state===state).length;
    add(labs,"p",rows.length+" candidates · "+count("user_confirmed")+" reviewed · "+
      count("unresolved")+" unresolved · "+count("rejected")+" rejected").id="lab-count";
    if(data.partial) add(labs,"p","Partial extraction. Check orientation and page limits. Use manual entry for omitted rows.");
    if(!rows.length) add(labs,"p","No supported rows detected. Check raw text or add an entry.");
    const done=count("user_confirmed")+count("rejected");
    const meter=add(labs,"progress");
    meter.max=rows.length||1;
    meter.value=done;
    meter.setAttribute("aria-label",done+" of "+rows.length+" decisions recorded");
    const actions=add(labs,"div");
    actions.className="actions";
    const panel=add(labs,"section");
    panel.id="lab-panel";
    panel.tabIndex=-1;
    const names=["name","value","unit","interval","flag"];
    const labels=["Test","Result","Unit","Reference","Reported flag"];
    function inspect(row) {
      panel.replaceChildren();
      add(panel,"h3",row?"Review one measurement":"Manual entry · user provided");
      if(row) {
        add(panel,"p",row.engine+" · "+(row.page?"Page "+row.page:"Manual")+
          (row.date?" · Report date "+row.date:"")+" · "+(row.state==="user_confirmed"?"user-reviewed transcription":row.state.replaceAll("_"," ")));
        add(panel,"pre",row.source||row.note||"Manual entry");
        add(panel,"p","Original · "+names.map(k=>row.original[k]||"—").join(" / "));
        if(row.corrected) add(panel,"p","User correction · "+names.map(k=>row.current[k]||"—").join(" / "));
        if(row.page) button(panel,"Inspect source page",()=>showPage(row.page,row));
        if(row.method==="ocr"){
          const evidence=row.evidence;
          if(evidence?.preview){
            add(panel,"strong","Source band · prepared grayscale image");
            const canvas=add(panel,"canvas");
            canvas.setAttribute("aria-label","Source row from page "+row.page);
            paintPreview(canvas,evidence.preview);
          } else add(panel,"p","Exact region unavailable. Inspect the page and check your original file.");
          add(panel,"p","OCR scores describe text recognition only. Check every field against your original before saving.");
          const proof=add(panel,"section");
          proof.className="field-proof";
          add(proof,"strong","Compare with the original");
          for(const [i,key] of names.entries()){
            const field=add(proof,"div");
            const check=evidence?.fields?.[key];
            const raw=row.original[key];
            add(field,"strong",labels[i]);
            add(field,"span",raw||"Not printed or not read");
            const tip=row.original.review_notes?.[key];
            if(tip)add(field,"span",tip).className="reader-warning";
            if(check){
              if(check.joined)add(field,"span","Page OCR · "+check.raw).className="reader-warning";
              const note=add(field,"span",check.joined?"Crop supports joined spacing · verify the source":check.inconclusive?
                "Inconclusive crop · "+(check.alternative||"unreadable"):check.different?
                "Enlarged reading differs · "+(check.alternative||"unreadable"):
                "Same text in enlarged reading");
              if(check.different||check.inconclusive)note.className="reader-warning";
            }else if(raw)add(field,"span","No separate reading");
            if(key==="unit" && row.original.unit_metadata?.status==="typography")
              add(field,"span","Typography candidate · "+row.original.normalized_unit);
            if(row.confirmed_unit && key==="unit")add(field,"span","User-confirmed · "+row.confirmed_unit);
            if(!["unit","value","interval"].includes(key))continue;
            const regions=evidence?.columns?.[key]||[];
            const points=regions.flatMap(box=>{
              const n=row.boxes.findIndex(b=>b.every((v,j)=>v===box[j]));
              return evidence.source_polygons?.[n]||[];
            });
            if(points.length && !row.association_uncertain){
              const at=[0,1].map(axis=>Math.min(9999,Math.max(0,
                Math.round(10000*points.reduce((s,p)=>s+p[axis],0)/points.length)))).join("-");
              button(field,"Inspect "+(key==="value"?"result":key==="interval"?"range":"unit")+" region",async()=>{
                const id=viewing?.id;
                await showPage(row.page,row);
                if(viewing?.id===id && selected===row && viewer.open){
                  await inspectPage(false,at);
                  if(selected===row)get("inspector").scrollIntoView({block:"nearest"});
                }
              });
            }
          }
          for(const reason of evidence?.signals||[])add(proof,"p",reason).className="reader-warning";
          for(const alt of evidence?.disagreements||[])
            add(panel,"p","Different OCR reading · "+alt).className="reader-warning";
        }
        for(const issue of row.current.issues) add(panel,"p",issue).className="reader-warning";
        if(row.state==="rejected"){panel.focus();return;}
      }
      const inputs={};
      function field(key,label){
        const score=row?.evidence?.confidence?.[key];
        const hint=row?.method==="ocr" ? (score==null?" · check source":" · OCR "+score+"/100"):"";
        const wrap=add(grid,"label",label+hint);
        if(score!=null && score<80) wrap.classList.add("reader-warning");
        const el=add(wrap,"input");
        el.maxLength=96;
        el.autocomplete="off";
        el.spellcheck=false;
        el.id="lab-"+key;
        el.value=row?.current[key]||"";
        if(key==="unit" || key==="interval" || key==="value"){
          const help=add(wrap,"small",{
            unit:"Compare letter case, µ and exponents. Never guess a missing prefix.",
            interval:"Copy both bounds and signs, or the single printed inequality.",
            value:"Check the decimal point, minus sign and any comparison symbol."
          }[key]);
          help.id="lab-hint-"+key;
          el.setAttribute("aria-describedby",help.id);
        }
        inputs[key]=el;
      }
      add(panel,"p","Clear a field to mark it missing. Save edits before confirming. Your confirmation checks transcription only, not clinical validity.");
      const grid=add(panel,"div");
      grid.className="lab-grid";
      names.forEach((k,i)=>field(k,labels[i]));
      if(!row){field("page","Source page");field("note","Source note (required without a page)");}
      const bar=add(panel,"div");
      bar.className="actions";
      button(bar,row?"Save correction":"Save manual entry",()=>send(row?"correct":"manual",row?.id||"",
        Object.fromEntries(Object.entries(inputs).map(([k,v])=>[k,v.value]))));
      if(row) {
        const acknowledge=button(bar,"I compared this row with the original",()=>{
          if(confirm("I compared every field in this transcription against the original source.")){
            send("acknowledge",row.id,{page:String(row.page||""),compared:true});
          }
        });
        acknowledge.disabled=!row.can_acknowledge;
        const confirmRow=button(bar,"Confirm source review",()=>{
          if(confirm("Have you compared this specific measurement with its source?")) send("confirm",row.id);
        });
        confirmRow.disabled=row.acknowledged_revision==null || row.current.issues.length>0 || row.state==="user_confirmed";
        grid.oninput=()=>{acknowledge.disabled=true;confirmRow.disabled=true;};
        button(bar,"Reject row",()=>send("reject",row.id));
      }
      panel.focus();
      panel.scrollIntoView({block:"nearest"});
    }
    button(actions,"Add manual result",()=>inspect(null));
    button(actions,"Clear results",()=>{if(confirm("Remove all temporary results and corrections?"))send("clear");});
    const search=add(actions,"input");
    search.type="search";
    search.placeholder="Search tests or units";
    search.setAttribute("aria-label",search.placeholder);
    const category=add(actions,"select");
    category.setAttribute("aria-label","Laboratory category");
    const groups=rows.map(r=>categoryFor(r.current.name));
    for(const label of ["All categories",...new Set(groups)])category.add(new Option(label,label));
    const matchCount=add(actions,"small");
    function applyFilter(){
      let shown=0;
      [...body.rows].forEach((tr,i)=>{
        const row=rows[i];
        const text=[row.current.name,row.current.unit].join(" ").toLowerCase();
        tr.hidden=(filtered && row.state!=="unresolved") ||
          (category.selectedIndex>0 && groups[i]!==category.value) ||
          !text.includes(search.value.trim().toLowerCase());
        if(!tr.hidden)shown++;
      });
      matchCount.textContent=shown+" matching rows";
    }
    search.oninput=category.onchange=applyFilter;
    let filtered=false;
    const toggle=button(actions,"Show unresolved",()=>{
      filtered=!filtered;
      applyFilter();
      toggle.textContent=filtered?"Show all results":"Show unresolved";
      toggle.setAttribute("aria-pressed",String(filtered));
      panel.replaceChildren();
    });
    toggle.disabled=!count("unresolved");
    const table=add(labs,"table");
    const head=add(add(table,"thead"),"tr");
    const cols=[...labels,"Review"];
    cols.forEach(label=>add(head,"th",label));
    const body=add(table,"tbody");
    rows.forEach((row,index)=>{
      const line=add(body,"tr");
      names.forEach((key,i)=>{add(line,"td",row.current[key]||"—").dataset.label=cols[i];});
      add(line.cells[0],"small",groups[index]+(row.page?" · p. "+row.page:" · manual")).className="study-meta";
      if(row.corrected)add(line.cells[1],"small","Original "+(row.original.value||"missing")).className="study-meta";
      const review=add(line,"td");
      if(row.current.issues.length)add(review,"small",row.current.issues[0]).className="study-meta";
      review.dataset.label="Review";
      add(review,"span",row.engine+" · "+row.state.replaceAll("_"," "));
      button(review,"Inspect",()=>inspect(row));
    });
    get("results").focus();
  }
  function clearPage() {
    switchView(false);
    get("review").hidden=true;
    get("crop").width=0;
    get("note").value="";
    get("correction").textContent="";
    get("compare").textContent="";
    version++;
    get("raw").textContent = "";
    get("alt").hidden = true;
    get("ocr").textContent = "";
    get("copy").disabled = true;
    get("warnings").replaceChildren();
    get("method").textContent = "";
    get("feedback").textContent = "";
  }
  function closeViewer() {
    viewing = null;
    clearTimeout(expiry);
    clearPage();
    viewer.close();
  }
  async function showPage(n,row=null) {
    const item = viewing;
    if (!item || n<1 || n>item.pages) return;
    clearPage();
    currentPage=n;
    selected=row;
    get("capture").textContent="";
    get("processed").disabled=true;
    const ticket = version;
    get("number").textContent = "Page " + n + " of " + item.pages;
    get("prev").disabled = n===1;
    get("next").disabled = n===item.pages;
    get("prev").onclick = () => showPage(n-1);
    get("next").onclick = () => showPage(n+1);
    get("feedback").textContent = "Loading page…";
    try {
      const page = await request("/page",item.id,null,n);
      if (ticket !== version || !viewer.open) return;
      const methods={pdf_text:"Direct PDF text",mixed:"Direct PDF text with separate OCR",ocr:"Printed English OCR"};
      get("method").textContent = (methods[page.method] || "No readable text") +
        " · " + labels[page.quality] + " · " + page.characters + " characters" +
        (page.ocr_confidence == null ? "" : " · OCR confidence " + page.ocr_confidence + "/100");
      get("alt").hidden = !page.alternate_ocr;
      get("ocr").textContent = page.alternate_ocr || "";
      get("copy").textContent = page.alternate_ocr ? "Copy direct text" : "Copy page text";
      for (const warning of [...page.warnings,...(page.review?.issues || [])]) {
        const li = document.createElement("li");
        li.textContent = warning;
        get("warnings").append(li);
      }
      get("raw").textContent = page.text || "No text available on this page.";
      capture=page.capture;
      get("processed").disabled=!capture;
      get("capture").textContent=capture?[capture.quality,
        "Rotation "+capture.rotation+"° · deskew "+capture.skew+"°",capture.perspective,...capture.warnings].join(" · "):"";
      showReview(page);
      get("raw").scrollTop = 0;
      get("copy").disabled = !page.text;
      get("feedback").textContent = "";
    } catch {
      if (ticket===version) {
        closeViewer();
        status("Page unavailable. Check sign-in or expiry.",true);
        refresh();
      }
    }
  }
  get("close").onclick = closeViewer;
  viewer.oncancel = closeViewer;
  get("copy").onclick = async () => {
    if (!viewing || !confirm("Copy this page to the system clipboard? It may remain there after deletion.")) return;
    try {
      await navigator.clipboard.writeText(get("raw").textContent);
      get("feedback").textContent = "Page copied.";
    } catch { get("feedback").textContent = "Clipboard unavailable. Select text manually."; }
  };
  get("delete").onclick = async () => {
    if (!viewing || !confirm("Delete the file and all extracted pages?")) return;
    const id = viewing.id;
    closeViewer();
    try { await remove(id); status("Document deleted."); }
    catch (err) { status(err.message,true); }
    await refresh();
    get("refresh").focus();
  };
  document.addEventListener("visibilitychange",()=>{
    if (document.hidden && viewer.open) closeViewer();
  });
  function open(item) {
    viewing = item;
    get("heading").textContent = item.filename + " · Review text";
    get("overview").textContent = item.pages + (item.pages===1?" page · ":" pages · ") + item.read_pages +
      " with text · " + item.review_pages + " to review";
    viewer.showModal();
    expiry = setTimeout(()=>{closeViewer(); status("Document expired."); refresh();},
      Math.max(0,Date.parse(item.expires)-Date.now()));
    showPage(1);
  }
  async function extract(item, button) {
    button.disabled = true;
    button.setAttribute("aria-busy","true");
    status("Starting extraction…");
    const work = request("/extract",item.id);
    const update = setTimeout(refresh,250);
    try {
      const info = await work;
      status(labels[info.extraction]);
    } catch (err) { status(err.message,true); }
    finally {clearTimeout(update); await refresh();}
  }
  function card(item) {
    const row = document.createElement("div");
    row.className = "doc-item";
    row.dataset.format=item.kind==="pdf"?"pdf":"image";
    const local=new Date(item.created);
    row.dataset.day=[local.getFullYear(),String(local.getMonth()+1).padStart(2,"0"),String(local.getDate()).padStart(2,"0")].join("-");
    const info = document.createElement("div");
    const title = document.createElement("strong");
    title.textContent = "Report "+item.id.slice(0,8)+" · "+item.filename + " · " + item.kind.toUpperCase() + " · " + size(item.size);
    const badge = document.createElement("span");
    badge.textContent = "Validated";
    const times = document.createElement("p");
    times.textContent = "Uploaded " + new Date(item.created).toLocaleDateString()+" · " + new Date(item.created).toLocaleTimeString() +
      " · Expires " + new Date(item.expires).toLocaleTimeString();
    const details = document.createElement("p");
    details.append(badge," · " + (item.kind!=="pdf" && item.extraction==="extracting" ? "Processing OCR…" : labels[item.extraction]));
    if (!item.can_extract && ["cancelled","failed"].includes(item.extraction))
      details.append(" · Retry limit reached. Delete and upload again.");
    info.append(title,times,details);
    const button = document.createElement("button");
    button.textContent = "Delete";
    button.setAttribute("aria-label","Delete " + item.filename + " uploaded " + new Date(item.created).toLocaleTimeString());
    button.onclick = async () => {
      if (!confirm("Delete this temporary document now?")) return;
      button.disabled = true;
      button.setAttribute("aria-busy","true");
      try {
        await remove(item.id);
        status("Document deleted.");
      } catch (err) { status(err.message,true); }
      await refresh();
      get("refresh").focus();
    };
    const actions = document.createElement("div");
    actions.className = "actions";
    function action(label,handler) {
      const b=document.createElement("button");
      b.className="read-action";
      b.textContent=label;
      b.onclick=()=>handler(b);
      actions.append(b);
    }
    if (item.can_extract) action(item.extraction==="waiting"?"Extract Text":"Retry extraction",b=>extract(item,b));
    if (item.extraction==="extracting") {
      const busy=document.createElement("progress");
      busy.setAttribute("aria-label","Extracting text");
      info.append(busy);
      action("Cancel extraction",async b=>{
        b.disabled=true;
        try {await request("/cancel",item.id); status("Stopping extraction…");}
        catch(err){status(err.message,true);}
        await refresh();
      });
    }
    if (item.extraction_available) action("View Extracted Text",()=>open(item));
    actions.append(button);
    row.append(info,actions);
    return row;
  }
  const fileQuery=get("filter");
  function filterFiles(){
    const term=fileQuery.value.trim().toLowerCase();
    const cards=[...list.children];
    const format=get("format").value, day=get("date").value;
    for(const card of cards)card.hidden=(format&&card.dataset.format!==format)||(day&&card.dataset.day!==day)||!card.firstChild.textContent.toLowerCase().includes(term);
    const matches=cards.filter(card=>!card.hidden).length;
    get("matches").textContent=(term||format||day)&&cards.length?(matches?matches+" matching files":"No matching files. Clear your search."):"";
  }
  fileQuery.oninput=get("format").onchange=get("date").onchange=filterFiles;
  get("clear").onclick=()=>{
    fileQuery.value=get("format").value=get("date").value="";
    filterFiles();
    fileQuery.focus();
  };
  function inventory(items){
    const values=items ? [items.length,items.filter(i=>i.extraction_available).length,
      items.filter(i=>i.extraction==="extracting").length] : ["—","—","—"];
    ["files","ready","work"].forEach((key,i)=>{
      document.getElementById("stat-"+key).textContent=values[i];
    });
  }
  async function refresh() {
    clearTimeout(timer);
    const current = ++revision;
    try {
      const {items} = await request();
      if (current !== revision) return;
      if (viewing && !items.some(i=>i.id===viewing.id)) closeViewer();
      inventory(items);
      list.replaceChildren(...items.map(card));
      filterFiles();
      if (!items.length) list.textContent = "No temporary documents. Browse files above to add one.";
      else timer = setTimeout(refresh, items.some(i=>i.extraction==="extracting") ? 1800 :
        Math.max(1500, Math.min(...items.map(i=>Date.parse(i.expires)))-Date.now()+250));
    } catch {
      if (current === revision) {
        closeViewer();
        inventory(null);
        list.textContent = "Could not load files. Check sign-in and refresh.";
      }
    }
  }
  function transfer(job) {
    return new Promise((resolve,reject) => {
      const xhr = job.xhr = new XMLHttpRequest();
      xhr.open("POST",api+"/content");
      xhr.timeout = 75000;
      for (const [k,v] of Object.entries(headers(job.id))) xhr.setRequestHeader(k,v);
      xhr.responseType = "json";
      xhr.upload.onprogress = e => {
        if (e.lengthComputable && e.total) progress.value = 100*e.loaded/e.total;
      };
      xhr.upload.onload = () => {
        progress.removeAttribute("value");
        status("Upload sent. Waiting for validation…");
      };
      xhr.onload = () => xhr.status === 201 && xhr.response?.state === "validated" ? resolve() :
        reject(new Error(xhr.response?.error || "Upload unconfirmed. Refresh the list."));
      xhr.onabort = xhr.onerror = xhr.ontimeout = () => reject(new Error("Upload interrupted. Refresh the list."));
      xhr.send(file);
    });
  }
  upload.onclick = async () => {
    if (!file || !ack.checked || task) return;
    const job = task = {};
    controls();
    progress.hidden = false;
    progress.removeAttribute("value");
    status("Preparing upload…");
    try {
      const ticket = await request("",null,{name:file.name, size:file.size, mime:file.type, acknowledged:true});
      job.id = ticket.id;
      if (!job.cancelled) {
        status("Uploading…");
        await transfer(job);
        fileQuery.value="";
        status("Upload accepted. File validated.");
      }
    } catch (err) { status(err.message,true); }
    finally {
      if (job.cancelled && job.id) {
        try {
          await remove(job.id);
          status("Upload cancelled.");
        } catch { status("Transfer stopped. Refresh to check whether a file remains.",true); }
      }
      task = file = null;
      progress.hidden = true;
      controls();
      await refresh();
    }
  };
  cancel.onclick = () => {
    if (task) {
      task.cancelled = true;
      status("Stopping upload…");
      task.xhr?.abort();
    } else {
      file = null;
      status("Selection cleared.");
    }
    controls();
  };
  get("browse").onclick = () => input.click();
  input.onchange = () => choose(input.files);
  ack.onchange = () => {
    if (file) status(ack.checked ? "Ready to upload" : "Review and acknowledge temporary use.");
    controls();
  };
  drop.ondragover = e => {e.preventDefault(); drop.classList.add("over");};
  drop.ondragleave = () => drop.classList.remove("over");
  drop.ondrop = e => {e.preventDefault(); drop.classList.remove("over"); choose(e.dataTransfer.files);};
  get("refresh").onclick = refresh;
  window.addEventListener("pagehide", () => {
    closeViewer();
    clearTimeout(timer);
    revision++;
    list.replaceChildren();
    inventory(null);
    fileQuery.value="";
    file = null;
    ack.checked = false;
    controls();
  });
  window.addEventListener("pageshow", e => {if (e.persisted) location.reload();});
  controls();
  refresh();
})();
