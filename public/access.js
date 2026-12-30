"use strict";
const google = document.getElementById("google");
if (google && !google.disabled) {
  google.onclick = async () => {
    google.disabled = true;
    google.setAttribute("aria-busy","true");
    const status = document.getElementById("google-error");
    status.hidden = false;
    status.textContent = "Opening Google…";
    try {
      const response = await fetch("/auth/google", {
        signal: AbortSignal.timeout(12000),
        method: "POST", headers: {"X-CSRF-Token": document.querySelector("[name=csrf_token]").value}
      });
      const result = await response.json();
      if (!response.ok || !result.url || !result.state) {
        status.textContent = result.error || "Could not start Google sign-in. Reload this page and try again.";
        google.removeAttribute("aria-busy");
        google.disabled = false;
        return;
      }
      // Only the one-use tab nonce. PKCE verifier and credentials stay on the server.
      sessionStorage.setItem("medinsight-oauth", result.state);
      location.assign(result.url);
    } catch {
      status.textContent = "Google could not start. Try again later or use email.";
      google.removeAttribute("aria-busy");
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
// Keep consent changes explicit. Never send them on input.
for(const action of document.querySelectorAll('input[name="action"][value="profile"],input[name="action"][value="consent"]')){
  const form=action.form;
  const fields=[...form.querySelectorAll("input:not([type=hidden])")];
  const note=document.createElement("small");
  note.setAttribute("role","status");
  form.append(note);
  form.addEventListener("input",()=>{
    const changed=fields.some(f=>f.type==="checkbox"?f.checked!==f.defaultChecked:f.value!==f.defaultValue);
    note.textContent=changed?"Unsaved changes. Save to apply.":"";
  });
}
document.querySelectorAll("form").forEach(form => {
  form.onsubmit = () => {
    if(form.getAttribute("aria-busy")==="true")return false;
    form.setAttribute("aria-busy","true");
    const button = form.querySelector("button.primary, button.link, button.guest");
    if (button) {
      button.disabled = true;
      button.setAttribute("aria-busy","true");
      button.textContent = "Please wait…";
    }
  };
});
window.addEventListener("pageshow", e => { if (e.persisted) location.reload(); });

const otp = document.getElementById("code");
if (otp) {
  const hint = document.getElementById("code-note");
  otp.oninput = () => {
    otp.value = otp.value.replace(/[^0-9]/g, "").slice(0,6);
    if (hint) hint.textContent = otp.value.length === 6 ? "Ready to submit" : "Enter all six digits";
  };
  otp.onpaste = event => {
    event.preventDefault();
    otp.value = event.clipboardData.getData("text");
    otp.oninput();
  };
  const resend = document.getElementById("resend");
  const label = resend.textContent;
  const deadline = Date.now() + Number(resend.dataset.seconds)*1000;
  function tick() {
    const left = Math.ceil((deadline-Date.now())/1000);
    resend.disabled = left > 0;
    resend.textContent = left > 0 ? label + " in " + left + "s" : label;
    if (left > 0) setTimeout(tick, 500);
  }
  tick();
}
const address = document.getElementById("email");
if (address) {
  const note = document.createElement("small");
  note.setAttribute("role","status");
  address.parentNode.after(note);
  address.oninput = () => {
    const domain = address.value.split("@").pop().toLowerCase();
    note.textContent = ["gmial.com","gmai.com","gmail.con"].includes(domain)
      ? "Did you mean gmail.com? Check the address before submitting." : "";
  };
}

const newPassword = document.querySelector('#password[autocomplete="new-password"]');
if (newPassword) {
  const feedback = document.createElement("small");
  feedback.setAttribute("role", "status");
  newPassword.parentNode.after(feedback);
  newPassword.addEventListener("input", () => {
    const value = newPassword.value;
    const varied = new Set(value).size >= 8;
    feedback.textContent = !value ? "" : value.trim().length < 12
      ? "Too short. Use at least 12 characters."
      : !varied ? "Weak. Avoid repeated characters."
      : value.length < 16 ? "Fair. Try a longer passphrase."
      : "Better length and variety. Avoid reused or predictable passwords.";
  });
}
