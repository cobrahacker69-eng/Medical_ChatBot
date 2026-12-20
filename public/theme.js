"use strict";
(() => {
  const root = document.documentElement;
  const system = matchMedia("(prefers-color-scheme: dark)");
  const transient = new Map();
  function read(key) {
    if (transient.has(key)) return transient.get(key);
    try { return localStorage.getItem("display-" + key); } catch { return null; }
  }
  function apply() {
    const choice = read("theme") || "system";
    root.classList.toggle("dark", choice === "dark" || (choice === "system" && system.matches));
    for (const key of ["large","contrast","reduce"]) {
      const active = read(key) === "on";
      root.classList.toggle(key,active);
      const field = document.getElementById(key);
      if (field) field.checked = active;
    }
    const select = document.getElementById("theme");
    if (select) select.value = choice;
    const toggle = document.querySelector("[data-theme]");
    if (toggle) {
      toggle.textContent = root.classList.contains("dark") ? "Light" : "Dark";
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
    apply();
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
  system.addEventListener("change",apply);
  window.addEventListener("storage",apply);
})();
