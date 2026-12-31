"use strict";
function authPhase(phase, message) {
  document.body.dataset.authPhase = phase;
  const status = document.querySelector("[role=status]");
  const heading = document.getElementById("auth-title");
  if (status) status.textContent = message;
  if (heading) {
    heading.textContent = phase === "error" ? "Sign-in couldn’t finish" :
      phase === "success" ? "You’re signed in" : "Connecting you to MedInsight";
  }
  document.querySelectorAll("[data-step]").forEach(step => {
    const done = phase === "success" || (phase === "verify" && step.dataset.step === "connect");
    if (done) step.dataset.done = "true";
    else delete step.dataset.done;
    if (step.dataset.step === phase) step.setAttribute("aria-current", "step");
    else step.removeAttribute("aria-current");
  });
}
(async () => {
  document.body.dataset.authActive = "true";
  const params = new URLSearchParams(location.search);
  history.replaceState(null, "", "/auth/callback");
  if (params.has("error") || params.getAll("code").length !== 1 || !params.get("code")?.trim()) {
    try { sessionStorage.removeItem("medinsight-oauth"); } catch { /* Storage unavailable */ }
    authPhase("error", "Google sign-in was cancelled or permission was declined. Return to sign in to retry.");
    return;
  }
  const state = sessionStorage.getItem("medinsight-oauth");
  sessionStorage.removeItem("medinsight-oauth");
  if (!state) throw Error();
  const token = await fetch("/auth/return-token", {cache:"no-store",signal:AbortSignal.timeout(12000)});
  if (!token.ok) throw Error();
  const csrf = (await token.json()).csrf;
  authPhase("verify", "Verifying your sign-in with MedInsight…");
  const code = params.get("code");
  const response = await fetch("/auth/callback", {
    method:"POST", signal:AbortSignal.timeout(30000), credentials:"same-origin", referrerPolicy:"same-origin",
    headers:{"X-CSRF-Token":csrf}, body:new URLSearchParams({state, code})
  });
  if (!response.ok || response.redirected || (await response.json()).authenticated !== true) throw Error();
  authPhase("success", "Sign-in confirmed. Opening your dashboard…");
  location.replace("/dashboard");
})().catch(() => {
  authPhase("error", "Google sign-in was cancelled or could not finish. Please start again or use email.");
});
