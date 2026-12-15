"use strict";
const google = document.getElementById("google");
if (google && !google.disabled) {
  google.onclick = async () => {
    google.disabled = true;
    const status = document.getElementById("google-error");
    status.hidden = false;
    status.textContent = "Opening Google…";
    try {
      const response = await fetch("/auth/google", {
        method: "POST", headers: {"X-CSRF-Token": document.querySelector("[name=csrf_token]").value}
      });
      const result = await response.json();
      if (!response.ok || !result.url || !result.state) throw Error();
      // Only the one-use tab nonce. PKCE verifier and credentials stay on the server.
      sessionStorage.setItem("medinsight-oauth", result.state);
      location.assign(result.url);
    } catch {
      status.textContent = "Google could not start. Try again later or use email.";
      google.disabled = false;
    }
  };
}
document.querySelectorAll("[data-reveal]").forEach(button => {
  button.onclick = () => {
    const field = document.getElementById(button.dataset.reveal);
    const show = field.type === "password";
    field.type = show ? "text" : "password";
    button.setAttribute("aria-pressed", String(show));
    button.setAttribute("aria-label", (show ? "Hide " : "Show ") + button.dataset.reveal);
  };
});
const confirmField = document.getElementById("confirm");
if (confirmField) {
  confirmField.form.oninput = () => confirmField.setCustomValidity(
    confirmField.value === document.getElementById("password").value ? "" : "Passwords must match."
  );
}
document.querySelector("[role=alert]")?.focus();
const registration = document.getElementById("signup-status");
if (registration) {
  const form = registration.closest("form");
  form.addEventListener("invalid", () => {
    registration.hidden = false;
    registration.textContent = "Not submitted. Check the highlighted field and try again.";
  }, true);
  form.addEventListener("submit", () => {
    registration.hidden = false;
    registration.textContent = "Submitting your registration…";
  });
}
document.querySelectorAll("form").forEach(form => {
  form.onsubmit = () => {
    const button = form.querySelector("button.primary, button.link");
    if (button) {
      button.disabled = true;
      button.textContent = "Please wait…";
    }
  };
});
window.addEventListener("pageshow", e => { if (e.persisted) location.reload(); });
