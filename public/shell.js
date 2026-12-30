"use strict";

const byId = id => document.getElementById(id);
const message = byId("message");
const thread = byId("thread");
const mobile = matchMedia("(max-width: 980px)");
// A blocked storage API must not prevent navigation or temporary chat.
const tabState = {
  getItem(key) {
    try { return sessionStorage.getItem(key); } catch { return null; }
  },
  setItem(key, value) {
    try { sessionStorage.setItem(key, value); }
    catch { throw new Error("Allow tab storage to reopen a selected chat."); }
  },
  removeItem(key) {
    try { sessionStorage.removeItem(key); } catch { /* Already unavailable */ }
  },
  remember(id) {
    try { this.setItem("thread", id); } catch { /* Server lists recent chats */ }
  }
};
let conversation = tabState.getItem("thread");
let turn = 0;
let busy = false;

function element(tag, text, style) {
  const node = document.createElement(tag);
  node.textContent = text;
  if (style) node.className = style;
  return node;
}

function navigation(open, focus = true) {
  byId("show").setAttribute("aria-expanded", String(open));
  byId("rail").hidden = !open;
  byId("show").hidden = open;
  document.querySelector("main").inert = open && mobile.matches;
  if (focus) byId(open ? "hide" : "show").focus();
}
navigation(!mobile.matches, false);
mobile.addEventListener("change", () => navigation(!mobile.matches, false));
byId("hide").onclick = () => navigation(false);
byId("show").onclick = () => navigation(true);
document.addEventListener("keydown", event => {
  if (event.key === "Escape" && mobile.matches && !document.querySelector("dialog[open]")) navigation(false);
});
function closeMobile() {
  if (mobile.matches) navigation(false);
}
document.querySelectorAll("#rail [aria-current=page]").forEach(link => {
  link.addEventListener("click",event=>{
    if (link.pathname === location.pathname && !location.hash && !location.search) {
      event.preventDefault();
      closeMobile();
      if (message) message.focus();
    }
  });
});
document.querySelectorAll("[data-chat]").forEach(button => {
  button.onclick = () => openChat(button.dataset.chat);
});
document.addEventListener("pointerdown", event => {
  if (!byId("rail").hidden && !byId("rail").contains(event.target) && !byId("privacy").open) closeMobile();
});
byId("details").onclick = () => byId("privacy").showModal();
if (byId("privacy-link")) byId("privacy-link").onclick = byId("details").onclick;
async function post(path, body) {
  let response;
  try {
    response = await fetch("/api/" + path, {
      method: "POST",
      headers: {"Content-Type": "application/json", "X-Restore-Required":"1", "X-CSRF-Token": document.querySelector("[name=csrf-token]").content,
        ...(path.endsWith("chat") && document.getElementById("skip-groq")?.checked ? {"X-Disable-AI":"1"} : {})},
      body: JSON.stringify(body),
      signal: AbortSignal.timeout(35000)
    });
  } catch {
    throw new Error("No response from the local server. Check your connection.");
  }
  if (response.status === 403 || response.status === 401) {
    throw new Error("Your session may have expired. Refresh the page and sign in again or continue as a guest.");
  }
  const result = await response.json().catch(() => null);
  if (!response.ok || !result) throw new Error(result?.error || "The request failed. Please retry.");
  return result;
}

async function readChats(id) {
  let response, value;
  try {
    response = await fetch(id ? "/api/restore" : "/api/conversations", {
    headers: id ? {"X-Conversation":id} : {}, cache:"no-store", signal:AbortSignal.timeout(35000)
  });
    value = await response.json();
  } catch {
    throw new Error("Could not restore chats. Check the local connection.");
  }
  if (!response.ok) throw new Error(value.error || "Chat unavailable.");
  return value;
}

function openChat(id) {
  tabState.removeItem("saved-thread");
  try { tabState.setItem("thread", id); }
  catch (error) { alert(error.message); return false; }
  location.assign("/");
}

const historyNote = byId("history-note");
const historyMenu = document.querySelector(".history");
function historyError(error) {
  historyMenu.open = true;
  historyNote.textContent = error.message;
}
byId("new").onclick = async () => {
  if (busy) return;
  if(byId("new").disabled)return;
  byId("new").disabled = true;
  byId("new").setAttribute("aria-busy","true");
  try {
    if (openChat((await post("new", {})).id) === false) byId("new").disabled = false;
  } catch (error) {
    historyError(error);
    byId("new").disabled = false;
  } finally { byId("new").removeAttribute("aria-busy"); }
};
const titleQuery=byId("find-history");
function filterHistory(){
  const query=titleQuery.value.toLowerCase().trim();
  const rows=[...byId("history-list").children];
  for(const row of rows)row.hidden=!row.firstChild.textContent.toLowerCase().includes(query);
  historyNote.textContent=!rows.length?"No temporary conversations.":
    rows.every(row=>row.hidden)?"No matching titles.":"Expires after 20 minutes idle";
}
titleQuery.oninput=filterHistory;
let historyVersion=0;
async function listHistory() {
  const current=++historyVersion;
  historyNote.textContent="Loading temporary chats…";
  try {
    const {items} = await readChats();
    if(current!==historyVersion)return;
    const list = byId("history-list");
    list.replaceChildren();
    for (const item of items) {
      const row = element("div", "", "history-row");
      const button = element("button", item.title);
      if (conversation === item.id && !tabState.getItem("saved-thread")) button.setAttribute("aria-current","true");
      button.onclick = () => openChat(item.id);
      const edit = element("button", "Rename");
      edit.onclick = async () => {
        const title = prompt("Temporary title · no personal information", item.title);
        if (!title) return;
        try {
          await post("rename", {conversation:item.id,title});
          if (document.querySelector("[data-chat]")) return location.reload();
          await listHistory();
        } catch (error) {historyError(error);}
      };
      const remove = element("button", "Delete");
      remove.onclick = async () => {
        if (!confirm("Delete this temporary chat and its safety context?")) return;
        try {
          await post("reset", {conversation:item.id});
          if (conversation === item.id) {
            tabState.removeItem("thread");
            location.reload();
          } else if (document.querySelector("[data-chat]")) location.reload();
          else await listHistory();
        } catch (error) {historyError(error);}
      };
      row.append(button, edit, remove);
      list.append(row);
    }
    filterHistory();
  } catch (error) {
    if(current===historyVersion){
      byId("history-list").replaceChildren();
      historyError(error);
    }
  }
}
historyMenu.ontoggle = () => {
  if(historyMenu.open)listHistory();
  else {
    historyVersion++;
    titleQuery.value="";
    byId("history-list").replaceChildren();
  }
};
window.addEventListener("pageshow", event => { if (event.persisted) location.reload(); });
