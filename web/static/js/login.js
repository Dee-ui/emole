// login.js: sends the username and password, then opens the chat page.
// Messages from the server are shown with textContent, never as HTML.
(function () {
  "use strict";
  const form = document.getElementById("loginForm");
  const errorBox = document.getElementById("error");
  const button = document.getElementById("submit");

  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    errorBox.textContent = "";
    button.disabled = true;
    button.textContent = "Signing in...";
    try {
      const res = await fetch("/api/login", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          username: document.getElementById("username").value.trim(),
          password: document.getElementById("password").value,
        }),
      });
      if (res.ok) {
        window.location.href = "/app";
        return;
      }
      const body = await res.json().catch(() => ({}));
      errorBox.textContent = typeof body.detail === "string" ? body.detail : "Sign in failed.";
    } catch (e) {
      errorBox.textContent = "Cannot reach the Emolé server. Is it running?";
    }
    button.disabled = false;
    button.textContent = "Sign in";
  });
})();
