"use strict";
document.querySelectorAll(".ask").forEach(b => b.onclick = () => b.nextElementSibling.showModal());
document.querySelectorAll("[data-cancel]").forEach(b => b.onclick = () => b.closest("dialog").close());
document.querySelectorAll("[data-temporary]").forEach(b => b.onclick = () => byId("new").click());
const savedId = sessionStorage.getItem("saved-thread");
function openSaved(id) {
  sessionStorage.setItem("saved-thread", id);
  location.assign("/");
}
document.querySelectorAll("[data-saved]").forEach(b => {
  b.onclick = () => openSaved(b.dataset.saved);
  if (b.dataset.saved === savedId) b.setAttribute("aria-current","true");
});
document.querySelectorAll("[data-new-saved]").forEach(b => b.onclick = async () => {
  if (busy) return;
  b.disabled = true;
  try { openSaved((await post("saved/new", {})).id); }
  catch (error) { b.disabled = false; alert(error.message); }
});

const systemTheme = matchMedia("(prefers-color-scheme: dark)");
const themeControl = byId("theme");
function applyTheme() {
  const theme = localStorage.getItem("display-theme") || "system";
  document.documentElement.classList.toggle("dark", theme === "dark" ||
    (theme === "system" && systemTheme.matches));
  if (themeControl) themeControl.value = theme;
}
if (themeControl) themeControl.onchange = () => {
  localStorage.setItem("display-theme", themeControl.value);
  applyTheme();
};
systemTheme.addEventListener("change", applyTheme);
window.addEventListener("storage", applyTheme);
applyTheme();

function reviewControl(box) {
  const button = element("button","Compare my own concern with memory","ask");
  const note = element("p","");
  note.setAttribute("role","status");
  button.onclick = async () => {
    note.textContent = "";
    try {
      const {matches} = await post("saved/review",{conversation,turn});
      note.textContent = matches.length ? "Self-reported matches may be outdated or conflicting. Verify before use. " +
        matches.map(m => [m.group,m.name,m.status,m.date].join(" / ")).join("; ") :
        "No matching entry. This does not exclude allergies or conditions.";
    } catch { note.textContent = "Comparison unavailable. Check consent and use only for your own current concern."; }
  };
  box.append(button,note);
}
