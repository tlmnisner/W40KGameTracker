/* Login/register page logic */
const $ = (s) => document.querySelector(s);

// Same-origin /api in production, port 8000 during local development.
const base = () =>
  location.hostname === "localhost" || location.hostname === "127.0.0.1"
    ? "http://127.0.0.1:8000"
    : "/api";

function toast(m, err) {
  const t = $("#toast");
  t.textContent = m;
  t.className = err ? "err" : "";
  t.style.display = "block";
  clearTimeout(toast.h);
  toast.h = setTimeout(() => (t.style.display = "none"), 3500);
}

async function api(method, path, body) {
  let r;
  const headers = {};
  if (body) headers["Content-Type"] = "application/json";
  try {
    r = await fetch(base() + path, {
      method,
      headers,
      body: body ? JSON.stringify(body) : undefined,
    });
  } catch (e) {
    throw new Error(
      "Can't reach the API at " +
        base() +
        ". Check that the server is running and allows CORS from this page.",
    );
  }
  if (r.status === 204) return null;
  const txt = await r.text();
  let data = null;
  try {
    data = txt ? JSON.parse(txt) : null;
  } catch (e) {
    data = txt;
  }
  if (!r.ok) {
    const d = data && data.detail;
    const msg = Array.isArray(d)
      ? d.map((x) => (x.loc || []).join(".") + ": " + x.msg).join("; ")
      : d || r.statusText;
    throw new Error(`${r.status} ${msg}`);
  }
  return data;
}

// Switch between login and register tabs.
$("#tabLogin").onclick = () => {
  $("#tabLogin").classList.add("primary");
  $("#tabRegister").classList.remove("primary");
  $("#loginForm").style.display = "block";
  $("#registerForm").style.display = "none";
};
$("#tabRegister").onclick = () => {
  $("#tabRegister").classList.add("primary");
  $("#tabLogin").classList.remove("primary");
  $("#registerForm").style.display = "block";
  $("#loginForm").style.display = "none";
};

$("#loginForm").addEventListener("submit", async (e) => {
  e.preventDefault();
  const username = $("#l_user").value.trim();
  const password = $("#l_pass").value;
  try {
    const res = await api("POST", "/auth/login", { username, password });
    localStorage.setItem("w40k_token", res.access_token);
    location.href = "index.html";
  } catch (err) {
    toast("Login failed: " + err.message.replace(/^\d+\s*/, ""), true);
  }
});

$("#registerForm").addEventListener("submit", async (e) => {
  e.preventDefault();
  const username = $("#r_user").value.trim();
  const password = $("#r_pass").value;
  const password2 = $("#r_pass2").value;
  if (password !== password2) {
    toast("Passwords do not match", true);
    return;
  }
  try {
    await api("POST", "/auth/register", { username, password });
  } catch (err) {
    toast("Registration failed: " + err.message.replace(/^\d+\s*/, ""), true);
    return;
  }
  // Auto-login after successful registration.
  try {
    const res = await api("POST", "/auth/login", { username, password });
    localStorage.setItem("w40k_token", res.access_token);
    location.href = "index.html";
  } catch (err) {
    toast("Registered, but auto-login failed. Please log in.", true);
    $("#tabLogin").click();
    $("#l_user").value = username;
  }
});

// If already logged in, go straight to the app.
(async () => {
  const token = localStorage.getItem("w40k_token");
  if (!token) return;
  try {
    await apiWithToken(token, "GET", "/auth/me");
    location.href = "index.html";
  } catch (e) {
    localStorage.removeItem("w40k_token");
  }
})();

async function apiWithToken(token, method, path) {
  const r = await fetch(base() + path, {
    method,
    headers: { Authorization: "Bearer " + token },
  });
  if (!r.ok) throw new Error(`${r.status} ${r.statusText}`);
  return r.json();
}
