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

  function status(message, failed=false) {
    get("status").textContent = message;
    get("status").classList.toggle("error",failed);
  }
  function controls() {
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
    const options = {method:page ? "GET" : path || data ? "POST":"GET", headers:headers(id), cache:"no-store",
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
    const [width,height,encoded] = info.preview;
    const canvas = get("crop");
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
    get("review").hidden=false;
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
  function clearPage() {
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
  async function showPage(n) {
    const item = viewing;
    if (!item || n<1 || n>item.pages) return;
    clearPage();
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
    const info = document.createElement("div");
    const title = document.createElement("strong");
    title.textContent = item.filename + " · " + item.kind.toUpperCase() + " · " + size(item.size);
    const badge = document.createElement("span");
    badge.textContent = "Validated";
    const times = document.createElement("p");
    times.textContent = "Uploaded " + new Date(item.created).toLocaleTimeString() +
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
  async function refresh() {
    clearTimeout(timer);
    const current = ++revision;
    try {
      const {items} = await request();
      if (current !== revision) return;
      if (viewing && !items.some(i=>i.id===viewing.id)) closeViewer();
      list.replaceChildren(...items.map(card));
      if (!items.length) list.textContent = "No temporary documents. Browse files above to add one.";
      else timer = setTimeout(refresh, items.some(i=>i.extraction==="extracting") ? 1800 :
        Math.max(1500, Math.min(...items.map(i=>Date.parse(i.expires)))-Date.now()+250));
    } catch {
      if (current === revision) {
        closeViewer();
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
    file = null;
    ack.checked = false;
    controls();
  });
  window.addEventListener("pageshow", e => {if (e.persisted) location.reload();});
  controls();
  refresh();
})();
