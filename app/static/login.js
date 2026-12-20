document.getElementById("login-form").addEventListener("submit", async ev => {
  ev.preventDefault();
  const err = document.getElementById("login-error"); err.hidden = true;
  try {
    await api("/api/auth/login", {method: "POST", body: {email: document.getElementById("email").value, password: document.getElementById("password").value}});
    location.href = "/admin";
  } catch (e) { err.textContent = e.message; err.hidden = false; }
});
