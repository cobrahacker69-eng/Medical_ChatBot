"use strict";
(() => {
  const root = document.documentElement;
  const system = matchMedia("(prefers-color-scheme: dark)");
  const transient = new Map();
  function read(key) {
    if (transient.has(key)) return transient.get(key);
    try { return localStorage.getItem("display-" + key); } catch { return null; }
  }
  function apply(themeOnly=false) {
    const stored=read("theme");
    const choice=["dark","light"].includes(stored)?stored:"system";
    root.classList.toggle("dark", choice === "dark" || (choice === "system" && system.matches));
    if(!themeOnly) for (const key of ["large","contrast","reduce"]) {
      const active = read(key) === "on";
      root.classList.toggle(key,active);
      const field = document.getElementById(key);
      if (field) field.checked = active;
    }
    const select = document.getElementById("theme");
    if (select && select.value!==choice) {
      select.value=choice;
      select.dispatchEvent(new Event("appearance"));
    }
    const toggle = document.querySelector("[data-theme]");
    if (toggle) {
      const target=root.classList.contains("dark") ? "Light" : "Dark";
      if(toggle.textContent===target)return;
      toggle.textContent = target;
      toggle.setAttribute("aria-label","Switch to " + toggle.textContent.toLowerCase() + " mode");
    }
  }
  function save(key,value) {
    try {
      localStorage.setItem("display-" + key,value);
      transient.delete(key);
    } catch {
      transient.set(key,value);
    }
    apply(key==="theme");
    const note=document.getElementById("display-note");
    if(note)note.textContent=transient.size?"Storage unavailable. Changes apply on this page only.":"Display preferences saved in this browser.";
  }
  apply();
  document.addEventListener("DOMContentLoaded", () => {
    apply();
    document.querySelector("[data-theme]")?.addEventListener("click",()=>
      save("theme",root.classList.contains("dark") ? "light" : "dark"));
    document.getElementById("theme")?.addEventListener("change",e=>save("theme",e.target.value));
    for (const key of ["large","contrast","reduce"]) {
      document.getElementById(key)?.addEventListener("change",e=>save(key,e.target.checked?"on":"off"));
    }
  });
  system.addEventListener("change",()=>apply(true));
  window.addEventListener("pageshow",e=>{if(e.persisted)apply();});
  window.addEventListener("storage",e=>{if(!e.key||e.key.startsWith("display-"))apply();});
})();
