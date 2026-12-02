// SHARED FILE: helpers used by every page. Change only through a team PR.

async function api(path, options = {}) {
  const opts = { headers: {}, ...options };
  if (opts.body && !(opts.body instanceof FormData)) {
    opts.headers["Content-Type"] = "application/json";
    opts.body = JSON.stringify(opts.body);
  }
  const res = await fetch(path, opts);
  let data = null;
  try { data = await res.json(); } catch (e) { /* no body */ }
  if (!res.ok) {
    let msg = data && data.detail ? data.detail : res.statusText;
    if (Array.isArray(msg)) msg = msg.map((m) => m.msg).join("; ");
    throw new Error(msg);
  }
  return data;
}

function esc(s) {
  return String(s ?? "").replace(/[&<>"']/g, (c) =>
    ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
}

function toast(message, isError = false) {
  let el = document.getElementById("toast");
  if (!el) { el = document.createElement("div"); el.id = "toast"; document.body.appendChild(el); }
  el.textContent = message;
  el.className = isError ? "error" : "";
  el.hidden = false;
  clearTimeout(toast._t);
  toast._t = setTimeout(() => { el.hidden = true; }, isError ? 6000 : 2500);
}

function nav(active) {
  const items = [
    ["index", "Home", "/static/index.html"],
    ["intake", "1. Add notes", "/static/intake.html"],
    ["ledger", "2. Ledger", "/static/ledger.html"],
    ["messages", "3. Thank-yous", "/static/messages.html"],
  ];
  document.getElementById("nav").innerHTML =
    "<strong>Wedding Gift Ledger</strong>" +
    items.map(([key, label, href]) =>
      `<a href="${href}" class="${key === active ? "active" : ""}">${label}</a>`).join("");
}

const GIFT_TYPES = ["unknown", "object", "clothing", "cash"];

function typeOptions(selected) {
  return GIFT_TYPES.map((t) =>
    `<option value="${t}" ${t === selected ? "selected" : ""}>${t}</option>`).join("");
}
