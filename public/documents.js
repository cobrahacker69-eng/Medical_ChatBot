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
  async function request(path="", id, data) {
    const options = {method:path || data ? "POST":"GET", headers:headers(id), cache:"no-store",
      signal:AbortSignal.timeout(30000)};
    if (data) {
      options.headers["Content-Type"] = "application/json";
      options.body = JSON.stringify(data);
    }
    const response = await fetch(api+path,options);
    const result = await response.json();
    if (!response.ok) throw new Error(result.error || "Refresh and try again.");
    return result;
  }
  const remove = id => request("/delete",id);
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
    details.append(badge," · Text extraction unavailable");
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
    row.append(info,button);
    return row;
  }
  async function refresh() {
    clearTimeout(timer);
    const current = ++revision;
    try {
      const {items} = await request();
      if (current !== revision) return;
      list.replaceChildren(...items.map(card));
      if (!items.length) list.textContent = "No temporary documents. Browse files above to add one.";
      else timer = setTimeout(refresh, Math.max(1500, Math.min(...items.map(i=>Date.parse(i.expires)))-Date.now()+250));
    } catch {
      if (current === revision) list.textContent = "Could not load files. Check sign-in and refresh.";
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
