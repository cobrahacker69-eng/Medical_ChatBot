"use strict";

const byId = id => document.getElementById(id);
const message = byId("message");
const thread = byId("thread");
const mobile = matchMedia("(max-width: 980px)");
let conversation = sessionStorage.getItem("thread");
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
document.querySelector("[aria-current]")?.addEventListener("click", closeMobile);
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
  const result = await response.json().catch(() => null);
  if (!response.ok || !result) throw new Error(result?.error || "The request failed. Please retry.");
  return result;
}

async function readChats(id) {
  let response, value;
  try {
    response = await fetch(id ? "/api/restore" : "/api/conversations", {
    headers: id ? {"X-Conversation":id} : {}, cache:"no-store"
  });
    value = await response.json();
  } catch {
    throw new Error("Could not restore chats. Check the local connection.");
  }
  if (!response.ok) throw new Error(value.error || "Chat unavailable.");
  return value;
}

function openChat(id) {
  sessionStorage.removeItem("saved-thread");
  sessionStorage.setItem("thread", id);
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
  byId("new").disabled = true;
  try {
    openChat((await post("new", {})).id);
  } catch (error) {
    historyError(error);
    byId("new").disabled = false;
  }
};
async function listHistory() {
  try {
    const {items} = await readChats();
    const list = byId("history-list");
    list.replaceChildren();
    historyNote.textContent = items.length ? "Expires after 20 minutes idle" : "No temporary conversations.";
    for (const item of items) {
      const row = element("div", "", "history-row");
      const button = element("button", item.title);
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
            sessionStorage.removeItem("thread");
            location.reload();
          } else if (document.querySelector("[data-chat]")) location.reload();
          else await listHistory();
        } catch (error) {historyError(error);}
      };
      row.append(button, edit, remove);
      list.append(row);
    }
  } catch (error) {historyError(error);}
}
historyMenu.ontoggle = () => { if (historyMenu.open) listHistory(); };
for (const pref of ["large", "contrast", "reduce"]) {
  const active = localStorage.getItem("display-" + pref) === "on";
  document.documentElement.classList.toggle(pref, active);
  const control = byId(pref);
  if (control) {
    control.checked = active;
    control.onchange = () => {
      localStorage.setItem("display-" + pref, control.checked ? "on" : "off");
      document.documentElement.classList.toggle(pref, control.checked);
    };
  }
}
window.addEventListener("pageshow", event => { if (event.persisted) location.reload(); });
