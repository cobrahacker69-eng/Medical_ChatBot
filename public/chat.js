"use strict";
const saving = Boolean(byId("storage") && savedId);
if (saving) {
  conversation = savedId;
  const threadType=byId("thread-type");
  if(threadType)threadType.textContent="Saved conversation";
  byId("storage").textContent = "Restoring saved chat";
}
const skipGroq = document.getElementById("skip-groq");
if (skipGroq) {
  skipGroq.checked = tabState.getItem("skip-groq")==="1";
  const status = document.querySelector(".status");
  const configured = status.textContent;
  function refreshMode() {
    status.textContent = skipGroq.checked ? "Groq off in tab" : configured;
  }
  refreshMode();
  skipGroq.onchange = () => {
    tabState.setItem("skip-groq", skipGroq.checked ? "1" : "0");
    refreshMode();
  };
}
function showError(error, retry) {
  const area = byId("error");
  area.hidden = false;
  area.textContent = error.message + " If this could be an emergency, call local emergency services now.";
  const button = element("button", "Retry");
  button.onclick = retry;
  area.append(button);
}

function disclosure(title, text) {
  const details = element("details", "", "more");
  if (["Warnings", "Boxed warning", "When not to use"].includes(title)) details.dataset.risk = "true";
  if (title === "Boxed warning") details.open = true;
  details.append(element("summary", title), element("p", text));
  return details;
}

function medicationCard(card) {
  const panel = element("section", "", "medicine");
  panel.append(element("strong", card.generic, "drug-title"),
    element("small", card.origin + (card.version ? " · Version " + card.version : "")));
  if (card.purpose) panel.append(element("p", card.purpose));
  const facts = element("dl", "");
  for (const [key, value] of Object.entries(card.fields)) {
    facts.append(element("dt", key), element("dd", value));
  }
  panel.append(facts);
  panel.append(element("small", "One US product example. Check your exact formulation. Missing sections do not mean there are no risks."));
  for (const [key, text] of Object.entries(card.sections)) {
    panel.append(disclosure(key, text));
  }
  if (card.terminology) panel.append(disclosure("RxNorm identifier", card.terminology));
  if (!card.daily) panel.append(element("small", "Exact DailyMed version unavailable."));
  return panel;
}

function sourceCard(source) {
  if (!source || typeof source.title !== "string" || typeof source.origin !== "string"
      || typeof source.url !== "string" || typeof URL.canParse === "function" && !URL.canParse(source.url)) return null;
  let url;
  try { url = new URL(source.url); } catch { return null; }
  if (url.username || url.password) return null;
  if (url.origin !== "https://medlineplus.gov" &&
      !(url.origin === "https://dailymed.nlm.nih.gov" && url.pathname === "/dailymed/drugInfo.cfm")) return null;
  const link = element("a", "", "source");
  link.append(element("strong", (source.provider || "MedlinePlus") + " · " + source.title + " ↗"),
    element("small", source.provider || source.origin.includes("National Library of Medicine")
      ? source.origin : source.origin + " · MedlinePlus, National Library of Medicine"));
  link.href = url.href;
  link.target = "_blank";
  link.rel = "noopener noreferrer";
  return link;
}

function actionCard(text, priority) {
  const card = element("section", "", "action");
  card.append(element("strong", priority ? "Act now" : "Next step"), element("div", text));
  return card;
}

function warnings(items, priority) {
  const section = element("section", "", "warnings");
  const list = element("ul", "");
  items.forEach(item => list.append(element("li", item)));
  section.append(element("strong", priority ? "Important" : "Warning signs"), list);
  return section;
}

function replyHeading(reply) {
  const heading = element("div", "", "reply-head");
  heading.append(element("strong", reply.label, "level"), element("small", reply.status));
  return heading;
}

function explanation(reply) {
  const section = element("section", "", "explanation");
  if (reply.summary) section.append(element("p", reply.summary, "meta"));
  if (reply.education?.length) {
    if (reply.guidance) section.append(element("p", reply.guidance));
    section.append(element("strong", "From the references"));
    for (const passage of reply.education) section.append(element("p", passage));
  } else if (reply.answer) section.append(element("p", reply.answer));
  for (const reason of reply.reasons || []) section.append(element("p", reason, "meta"));
  return section;
}

function questionCard(text) {
  return element("p", text, "question");
}

function render(reply, latest = true) {
  const box = element("article", "", "reply " + reply.level);
  box.append(replyHeading(reply));
  const priority = ["emergency", "urgent"].includes(reply.level);
  if (priority) box.append(actionCard(reply.action, true));
  if (priority) {
    const emergency = element("a", "Emergency Assistance", "care-link");
    emergency.href = "/emergency";
    box.append(emergency);
  }
  box.append(explanation(reply));
  if (!priority) {
    const routes = new Map([
      ["reports", ["Open medical reports", "/reports"]],
      ["hospital", ["Find hospitals", "/care?kind=hospital"]],
      ["clinic", ["Find clinics", "/care?kind=clinic"]],
      ["care", ["Find care", "/care"]]
    ]);
    const reading = new Map([["ear", ["Earache","003046"]],["wrist", ["Wrist pain","003175"]]]);
    if (routes.has(reply.navigation)) {
      const [label,path] = routes.get(reply.navigation);
      const a = element("a", label, "care-link");
      a.href = path;
      box.append(a);
    }
    if (reading.has(reply.reading)) {
      const [title,id] = reading.get(reply.reading);
      const a = element("a", "Background reading · MedlinePlus · "+title, "care-link");
      a.href = "https://medlineplus.gov/ency/article/"+id+".htm";
      a.target = "_blank";
      a.rel = "noopener noreferrer";
      box.append(a);
    }
  }
  if (reply.crisis) {
    const support = element("p", "You deserve support. In India, Tele MANAS is available around the clock. ");
    const phone = element("a", "14416");
    phone.href = "tel:+9114416?oai_link_source=model_response_hotline";
    support.append(phone);
    box.append(support);
  }
  if (!priority && reply.action) box.append(actionCard(reply.action, false));
  if (reply.warnings.length) box.append(warnings(reply.warnings, priority));
  for (const card of reply.medications || []) box.append(medicationCard(card));
  const links = [];
  const references = element("div", "", "references");
  for (const source of reply.sources) {
    const link = sourceCard(source);
    if (!link) continue;
    links.push(link.href);
    references.append(link);
  }
  if (links.length) {
    const details = element("details", "", "evidence");
    details.append(element("summary", "Educational references (" + links.length + ")"),
      element("small", "For background reading. Urgency is assessed separately."), references);
    box.append(details);
  }
  if (reply.notice) {
    const notice = element("p", reply.notice, "meta");
    if (priority) box.append(notice);
    else box.querySelector(".reply-head").after(notice);
  }
  if (reply.question) box.append(questionCard(reply.question));
  thread.querySelector(".review")?.remove();
  if (saving && latest && !priority && thread.hasAttribute("data-review")) {
    const review = element("div", "", "review");
    reviewControl(review);
    box.append(review);
  }
  thread.append(box);
  const content = [box.innerText, ...links, "Unvalidated educational prototype. Cannot diagnose or rule out emergencies."].join("\n");
  const copy = element("button", "Copy response", "copy");
  copy.onclick = async () => {
    try {
      await navigator.clipboard.writeText(content);
      copy.textContent = "Copied";
    } catch {
      copy.textContent = "Copy blocked. Select the text manually.";
    }
  };
  box.append(copy);
  if (reply.action && reply.level !== "emergency") {
    const care = element("a", "Find medical care", "care-link");
    care.href = "/care";
    box.append(care);
    for(const [category,label] of [["hospital","Nearby hospitals"],["clinic","Search clinics"]]){
      const action=element("a",label,"care-link");
      action.href="/care?kind="+category;
      box.append(action);
    }
  }
  if (!latest) return;
  if (reply.question && reply.choices?.length) {
    const group = element("div", "", "choices");
    group.setAttribute("role", "group");
    group.setAttribute("aria-label", reply.question);
    for (const choice of reply.choices) {
      const option = element("button", choice);
      option.onclick = () => {
        if (busy || message.value.trim()) return;
        message.value = choice;
        byId("composer").requestSubmit();
      };
      group.append(option);
    }
    box.querySelector(".question").after(group);
  }
  box.scrollIntoView({block: "start"});
}

function update() {
  byId("send").disabled = busy || message.disabled || !message.value.trim();
  byId("new").disabled = busy;
  // A suggestion submits immediately. Wait until the server has restored the turn.
  for (const prompt of document.querySelectorAll("[data-prompt]")) {
    prompt.disabled = busy || message.disabled;
  }
  for (const option of thread.querySelectorAll(".choices button")) {
    option.disabled = busy || !!message.value.trim();
  }
  byId("count").textContent = message.value.length + " / 1,000";
}

async function send(data, bubble) {
  if (busy) return;
  busy = true;
  update();
  byId("error").hidden = true;
  byId("welcome").hidden = true;
  const loading = element("p", "Checking your message…", "pending");
  thread.append(bubble, loading);
  loading.scrollIntoView();
  try {
    if (!data.conversation) {
      conversation = data.conversation = (await post("new", {})).id;
      tabState.remember(conversation);
    }
    const reply = await post(saving ? "saved/chat" : "chat", data);
    loading.remove();
    thread.querySelector(".choices")?.remove();
    render(reply);
    if (reply.unconfirmed) {
      message.disabled = true;
      byId("storage").textContent = "Save unconfirmed. Reload.";
    } else turn++;
  } catch (error) {
    loading.remove();
    bubble.remove();
    if (!message.value) message.value = data.message;
    showError(error, () => {
      if (message.value === data.message) message.value = "";
      send(data, bubble);
    });
  } finally {
    busy = false;
    update();
  }
}

byId("composer").onsubmit = event => {
  event.preventDefault();
  const text = message.value.trim();
  if (!text || busy || message.disabled) return;
  message.value = "";
  message.focus();
  send({conversation, turn, message:text, id:crypto.randomUUID()}, element("p", text, "mine"));
};
message.oninput = update;
message.onkeydown = event => {
  if (event.key === "Enter" && !event.shiftKey && !event.isComposing && (document.documentElement.dataset.sendKey !== "ctrl" || event.ctrlKey || event.metaKey)) {
    event.preventDefault();
    byId("composer").requestSubmit();
  }
};
document.querySelectorAll("[data-prompt]").forEach(button => {
  button.onclick = () => {
    message.value = button.dataset.prompt;
    update();
    byId("composer").requestSubmit();
  };
});

async function restoreChat() {
  busy = true;
  update();
  byId("error").hidden = true;
  try {
    const {items} = saving ? {items:[{id:savedId}]} : await readChats();
    if (conversation && !items.some(item => item.id === conversation)) {
      thread.replaceChildren();
      tabState.removeItem("thread");
      conversation = null;
      turn = 0;
      message.value = "";
      message.disabled = false;
      byId("welcome").hidden = false;
    }
    if (!conversation) {
      if (!items.length) return;
      conversation = items[0].id;
      tabState.remember(conversation);
    }
    let snapshot;
    if (saving) {
      const result = await fetch("/api/saved/restore", {headers:{"X-Conversation":savedId},cache:"no-store"});
      snapshot = await result.json();
      if (!result.ok) throw new Error(snapshot.error);
      byId("storage").textContent = "Saved / " + snapshot.title;
      message.disabled = false;
    } else snapshot = await readChats(conversation);
    turn = snapshot.turn;
    thread.replaceChildren();
    byId("welcome").hidden = turn > 0;
    for (const entry of snapshot.messages) {
      if (entry.role === "user") thread.append(element("p", entry.text, "mine"));
      else render(entry.reply, entry === snapshot.messages.at(-1));
    }
  } catch (error) {
    byId("welcome").hidden = true;
    if (saving) {
      thread.replaceChildren();
      byId("storage").textContent = "Saved chat unavailable";
    }
    message.disabled = true;
    showError(error, () => { message.disabled = false; restoreChat(); });
  } finally {
    busy = false;
    update();
  }
}
restoreChat();
document.addEventListener("visibilitychange", () => {
  if (!document.hidden && !busy && conversation) restoreChat();
});

// Temporary conversations only. Never persist summaries in browser storage.
(() => {
  const open=byId("review-open"), dialog=byId("review-chat");
  if(!open || saving)return;
  const facts=byId("review-facts"), note=byId("review-note"), status=byId("review-status");
  const save=byId("review-save");
  let snapshot, owner, serial=0;
  open.hidden=false;
  function clear(){
    serial++;
    snapshot=null;
    facts.replaceChildren();
    note.value=status.textContent="";
  }
  dialog.onclose=clear;
  byId("review-close").onclick=()=>dialog.close();
  document.addEventListener("visibilitychange",()=>{if(document.hidden)dialog.close();});
  addEventListener("pagehide",()=>dialog.close());
  async function load(edit){
    const id=++serial;
    save.disabled=note.disabled=true;
    status.textContent=edit?"Saving…":"Reading this conversation…";
    try{
      if(!owner)throw new Error("Send a message to start a temporary conversation.");
      const data=await post("summary",edit?{conversation:owner,turn:snapshot.turn,
        revision:snapshot.revision,correction:note.value}:{conversation:owner});
      if(id!==serial||!dialog.open||owner!==conversation)return;
      snapshot=data;
      facts.replaceChildren();
      function line(title,value){
        if(!value)return;
        facts.append(element("strong",title),element("p",value));
      }
      line("Your correction",data.correction);
      line("Opening message for this topic",data.concern);
      for(const [key,value] of Object.entries(data.details))line("Reported "+key,value);
      for(const entry of data.notes)line("Earlier wording · turn "+entry.turn,entry.text);
      line("Last guidance",data.action);
      line("Open question",data.question);
      note.value=data.correction;
      save.disabled=note.disabled=false;
      status.textContent=edit?"Summary updated for this temporary chat.":"";
    }catch(error){
      if(id===serial){facts.replaceChildren();status.textContent=error.message;}
    }
  }
  open.onclick=()=>{clear();owner=conversation;dialog.showModal();load(false);};
  save.onclick=()=>load(true);
})();
