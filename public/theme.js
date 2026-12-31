"use strict";
(() => {
  const root = document.documentElement;
  const system = matchMedia("(prefers-color-scheme: dark)");
  const transient = new Map();
  const defaults = {theme:"system",large:"off",contrast:"off",reduce:"off",accent:"emerald",ambient:"on",pointer:"on","text-size":"normal",density:"comfortable","chat-width":"focused","send-key":"enter"};
  const choices = {theme:["system","light","warm","dark","midnight"],accent:["emerald","ocean","violet","amber"],"text-size":["normal","medium","large"],density:["comfortable","compact","spacious"],"chat-width":["focused","wide"],"send-key":["enter","ctrl"]};
  function read(key) {
    let value;
    if (transient.has(key)) value = transient.get(key);
    else try { value = localStorage.getItem("display-" + key); } catch { /* unavailable */ }
    return (choices[key] || ["on","off"]).includes(value) ? value : defaults[key];
  }
  function apply() {
    const choice = read("theme");
    root.dataset.palette = choice === "system" ? (system.matches ? "dark" : "light") : choice;
    root.classList.toggle("dark", ["dark","midnight"].includes(root.dataset.palette));
    for (const key of ["large","contrast","reduce"]) {
      const active = read(key) === "on";
      root.classList.toggle(key,active);
      const field = document.getElementById(key);
      if (field) field.checked = active;
    }
    for (const key of ["accent","ambient","pointer","text-size","density","chat-width","send-key"]) {
      root.setAttribute("data-" + key,read(key));
    }
    const select = document.getElementById("theme");
    if (select && select.value !== choice) {
      select.value = choice;
      select.dispatchEvent(new Event("appearance"));
    }
    document.querySelectorAll("[data-display]").forEach(field => {
      const value = read(field.dataset.display);
      if (field.type === "checkbox") field.checked = value === "on";
      else field.value = value;
    });
    for (const toggle of document.querySelectorAll("[data-theme]")) {
      const target = root.classList.contains("dark") ? "Light" : "Dark";
      toggle.textContent = target;
      toggle.setAttribute("aria-label","Switch to " + target.toLowerCase() + " mode");
    }
    const keyNote = document.getElementById("keys");
    if (keyNote) keyNote.textContent = read("send-key")==="ctrl" ? "Ctrl / Cmd + Enter to send" : "Shift + Enter for a new line";
  }
  function write(key,value) {
    if (!Object.hasOwn(defaults,key)) return;
    try {
      localStorage.setItem("display-"+key,value);
      transient.delete(key);
    } catch { transient.set(key,value); }
  }
  function note() {
    const el = document.getElementById("display-note");
    if (el) el.textContent = transient.size ? "Storage unavailable. Changes apply on this page only." : "Display preferences saved in this browser.";
  }
  function save(key,value) {
    write(key,value);
    if (key==="large") write("text-size",value==="on"?"large":"normal");
    if (key==="text-size") write("large",value==="large"?"on":"off");
    apply();
    note();
  }
  apply();
  document.addEventListener("DOMContentLoaded", () => {
    apply();
    document.querySelectorAll("[data-theme]").forEach(toggle => toggle.addEventListener("click",() => save("theme", root.classList.contains("dark") ? "light" : "dark")));
    document.getElementById("theme")?.addEventListener("change",e=>save("theme",e.target.value));
    for (const key of ["large","contrast","reduce"]) {
      document.getElementById(key)?.addEventListener("change",e=>save(key,e.target.checked?"on":"off"));
    }
    document.querySelectorAll("[data-display]").forEach(field=>field.addEventListener("change",()=>save(field.dataset.display,field.type==="checkbox"?(field.checked?"on":"off"):field.value)));
    document.getElementById("restore-display")?.addEventListener("click",()=>{
      // Reset only these visual preferences. Do not touch session, consent or data storage.
      for(const [key,value] of Object.entries(defaults)) write(key,value);
      apply(); note();
    });
  });
  system.addEventListener("change",apply);
  window.addEventListener("pageshow",e=>{if(e.persisted)apply();});
  window.addEventListener("storage",e=>{if(!e.key||e.key.startsWith("display-"))apply();});
})();
