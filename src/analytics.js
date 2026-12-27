/* Consent banner for GA4. The tag itself is injected from the page head,
   and only on the site's own hostnames, and only when a measurement ID is set. */
(function () {
  var KEY = "fran_consent";

  function readConsent() {
    try {
      var value = localStorage.getItem(KEY);
      if (value === "granted" || value === "denied") return value;
    } catch (err) { /* private mode */ }
    return "";
  }

  function writeConsent(choice) {
    try { localStorage.setItem(KEY, choice); } catch (err) { /* ignore */ }
  }

  function start() {
    if (typeof window.gtag !== "function") return;
    var bar = document.getElementById("fran-consent");
    if (!bar || readConsent()) return;
    bar.hidden = false;
    bar.setAttribute("role", "dialog");
    bar.setAttribute("aria-labelledby", "fran-consent-title");
    bar.addEventListener("click", function (event) {
      var target = event.target;
      if (!target || !target.closest) return;
      var button = target.closest("button[data-consent]");
      if (!button) return;
      var choice = button.getAttribute("data-consent") === "granted" ? "granted" : "denied";
      writeConsent(choice);
      window.gtag("consent", "update", {
        ad_storage: choice, ad_user_data: choice, ad_personalization: choice, analytics_storage: choice
      });
      bar.hidden = true;
    });
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", start);
  else start();
})();
