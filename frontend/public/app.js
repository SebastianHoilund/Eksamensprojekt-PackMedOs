"use strict";

const API_BASE = "http://localhost:8000/api/v1";

// JWT is kept in sessionStorage only.
const getToken = () => sessionStorage.getItem("token");
const setToken = (token) => sessionStorage.setItem("token", token);

async function api(path, options = {}) {
  const headers = { "Content-Type": "application/json", ...(options.headers || {}) };
  const token = getToken();
  if (token) headers.Authorization = `Bearer ${token}`;
  const res = await fetch(`${API_BASE}${path}`, { ...options, headers });
  if (!res.ok) throw new Error(`${res.status} ${res.statusText}`);
  return res.status === 204 ? null : res.json();
}

function showView(name) {
  document.getElementById("app").textContent = `Visning: ${name}`;
}

document.querySelectorAll("nav [data-view]").forEach((btn) => {
  btn.addEventListener("click", () => showView(btn.dataset.view));
});

showView("stream");
