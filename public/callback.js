"use strict";
(async () => {
  const params = new URLSearchParams(location.search);
  history.replaceState(null, "", "/auth/callback");
  if (params.has("error") || !params.has("code")) {
    sessionStorage.removeItem("medinsight-oauth");
    document.querySelector("[role=status]").textContent = "Google sign-in was cancelled or permission was declined. Return to sign in to retry.";
    return;
  }
  const state = sessionStorage.getItem("medinsight-oauth");
  sessionStorage.removeItem("medinsight-oauth");
  if (!state) throw Error();
  const token = await fetch("/auth/return-token", {cache:"no-store",signal:AbortSignal.timeout(12000)});
  if (!token.ok) throw Error();
  const csrf = (await token.json()).csrf;
  const code = params.has("error") || params.getAll("code").length !== 1 ? "" : params.get("code");
  const response = await fetch("/auth/callback", {
    method:"POST", signal:AbortSignal.timeout(30000), credentials:"same-origin", referrerPolicy:"same-origin",
    headers:{"X-CSRF-Token":csrf}, body:new URLSearchParams({state, code})
  });
  if (!response.ok || response.redirected || (await response.json()).authenticated !== true) throw Error();
  location.replace("/dashboard");
})().catch(() => {
  document.querySelector("[role=status]").textContent =
    "Google sign-in was cancelled or could not finish. Please start again or use email.";
});
