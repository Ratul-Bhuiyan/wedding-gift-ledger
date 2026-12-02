// Person C: thank-you drafts and tracker.
nav("messages");
const $ = (id) => document.getElementById(id);
let data = null;

const LABEL = { not_thanked: "not drafted", drafted: "drafted", sent: "sent", waiting: "waiting for info" };

function card(r) {
  const h = r.household;
  const gifts = r.gifts.map((g) => g.type === "cash" ? "a gift" : g.description || g.type).join(", ");
  const head = `
    <div class="row between">
      <div><strong>${esc(h.label)}</strong>
        <span class="badge ${r.status}">${LABEL[r.status]}</span>
        ${r.stale ? '<span class="badge stale">info changed: re-draft</span>' : ""}
        <div class="muted">${esc(gifts)}</div></div>
    </div>`;
  if (r.status === "waiting") {
    return `<div class="card" data-id="${h.id}">${head}
      <p class="muted">${esc(r.reason)}. <a href="/static/ledger.html">Add the missing info in the ledger</a>.</p></div>`;
  }
  const lang = r.language;
  return `<div class="card" data-id="${h.id}">${head}
    <div class="row" style="margin:8px 0">
      <select data-role="lang">
        <option value="en" ${lang === "en" ? "selected" : ""}>English</option>
        <option value="bn" ${lang === "bn" ? "selected" : ""}>বাংলা</option>
      </select>
      <button data-action="draft">${r.draft_text ? "Re-draft" : "Write draft"}</button>
    </div>
    ${r.draft_text ? `
      <textarea data-role="text">${esc(r.draft_text)}</textarea>
      <div class="row" style="margin-top:6px">
        <button data-action="save">Save edits</button>
        <button data-action="copy">Copy</button>
        ${r.status === "sent"
          ? '<button data-action="reset">Undo "sent"</button>'
          : '<button class="primary" data-action="sent">Mark as sent</button>'}
      </div>` : ""}
  </div>`;
}

function render() {
  const c = data.counts;
  const stat = (n, l) => `<div class="stat"><b>${n}</b>${l}</div>`;
  $("stats").innerHTML = stat(c.total, "guests") + stat(c.sent, "sent") + stat(c.drafted, "drafted")
    + stat(c.not_thanked, "not drafted") + stat(c.waiting, "waiting for info");
  const f = $("filter").value;
  const rows = data.households.filter((r) => f === "all" || r.status === f);
  $("list").innerHTML = rows.map(card).join("") || '<p class="muted">Nobody in this group.</p>';
  const showUnknown = f === "all" || f === "waiting";
  $("unidentified").innerHTML = showUnknown && data.unidentified.length ? `
    <h2>Gifts from someone not identified yet</h2>
    ${data.unidentified.map((u) => `<div class="card">
      <strong>${esc(u.description || "unknown gift")}</strong>
      <span class="muted"> · note said: ${esc(u.giver_hint || "nothing")}</span>
      <p class="muted">No message possible until you know who gave it.
        <a href="/static/ledger.html">Identify in the ledger</a>.</p></div>`).join("")}` : "";
}

async function load() {
  try { data = await api("/api/messages/tracker"); render(); }
  catch (e) { toast(e.message, true); }
}

async function act(fn, okMessage) {
  try { await fn(); if (okMessage) toast(okMessage); } catch (e) { toast(e.message, true); }
  load();
}

$("list").addEventListener("click", (ev) => {
  const btn = ev.target.closest("[data-action]");
  if (!btn) return;
  const box = btn.closest("[data-id]");
  const id = box.dataset.id;
  const lang = box.querySelector("[data-role=lang]");
  const text = box.querySelector("[data-role=text]");
  switch (btn.dataset.action) {
    case "draft":
      return act(() => api(`/api/messages/${id}/draft`, { method: "POST", body: { language: lang.value } }));
    case "save":
      return act(() => api(`/api/messages/${id}/draft`, { method: "PUT", body: { text: text.value } }), "Saved");
    case "copy":
      return navigator.clipboard.writeText(text.value).then(() => toast("Copied"));
    case "sent":
      return act(() => api(`/api/messages/${id}/sent`, { method: "POST" }), "Marked as sent");
    case "reset":
      return act(() => api(`/api/messages/${id}/reset`, { method: "POST" }));
  }
});

$("filter").onchange = () => data && render();
const draftAll = (language) => act(async () => {
  const r = await api("/api/messages/draft-all", { method: "POST", body: { language } });
  toast(`Drafted ${r.drafted.length}. ${r.skipped_waiting.length} waiting for info.`);
});
$("draftAllEn").onclick = () => draftAll("en");
$("draftAllBn").onclick = () => draftAll("bn");

load();
