// Person B: ledger screen (search + needs-info + editing gifts).
nav("ledger");
const $ = (id) => document.getElementById(id);
let view = "search";

const taka = (n) => "৳" + Number(n).toLocaleString("en-US");

function amountText(g) {
  if (g.amount_known) return taka(g.amount);
  return g.type === "cash" ? "amount not recorded" : "";
}

function giftEditor(g) {
  const needsGiver = !g.household_id;
  return `
  <div class="gift" data-gift="${g.id}">
    <div class="row between">
      <div>
        <strong>${esc(g.description || "contents unknown")}</strong>
        <span class="badge">${esc(g.type)}</span>
        ${g.missing.map((m) => `<span class="chip">missing ${esc(m)}</span>`).join("")}
        <div class="muted">${esc(g.wedding_name || "")} ${esc(g.wedding_date || "")}
          ${amountText(g) ? " · " + esc(amountText(g)) : ""}
          ${g.giver_hint ? " · note said: " + esc(g.giver_hint) : ""}</div>
      </div>
    </div>
    <div class="row" style="margin-top:6px">
      ${needsGiver ? `<input data-f="giver_name" placeholder="Who gave it? (name)">
        <label><input type="checkbox" data-f="is_family"> family</label>` : ""}
      <select data-f="type">${typeOptions(g.type)}</select>
      <input data-f="description" placeholder="What was it?" value="${esc(g.description || "")}">
      <input data-f="amount" type="number" min="1" style="width:110px"
             placeholder="amount ৳" value="${g.amount ?? ""}">
      <button data-action="save">Save</button>
    </div>
  </div>`;
}

function householdCard(r) {
  const h = r.household;
  const known = r.known_total !== null ? `Known total ${taka(r.known_total)}` : "No amounts recorded";
  const unknown = r.unknown_amounts ? ` · ${r.unknown_amounts} envelope amount(s) not recorded` : "";
  const alias = h.members.filter((m) => m !== h.display_name);
  return `
  <div class="card">
    <div class="row between">
      <div><strong>${esc(h.label)}</strong>
        ${h.relation ? `<span class="badge">${esc(h.relation)}</span>` : ""}
        ${alias.length ? `<div class="muted">Also: ${esc(alias.join(", "))}</div>` : ""}
        ${r.matched_on && r.matched_on !== h.display_name
          ? `<div class="muted">Matched on: ${esc(r.matched_on)}</div>` : ""}</div>
      <div class="muted">${esc(known + unknown)}</div>
    </div>
    ${r.gifts.map(giftEditor).join("")}
  </div>`;
}

async function loadSearch() {
  const q = $("q").value;
  const data = await api("/api/ledger/search?q=" + encodeURIComponent(q));
  $("results").innerHTML = data.results.length
    ? data.results.map(householdCard).join("")
    : `<p class="muted">${q ? "Nobody found with that name." : "Nothing saved yet. Add notes first."}</p>`;
}

async function loadNeeds() {
  const data = await api("/api/ledger/needs-info");
  $("needsCount").textContent = data.gifts.length ? `(${data.gifts.length})` : "";
  $("needs").innerHTML = data.gifts.length
    ? data.gifts.map((g) => `<div class="card">${giftEditor(g)}</div>`).join("")
    : '<p class="muted">Nothing waiting. Every gift has a giver and contents.</p>';
}

async function refresh() {
  try {
    await (view === "search" ? loadSearch() : loadNeeds());
    if (view === "search") {
      const d = await api("/api/ledger/needs-info");
      $("needsCount").textContent = d.gifts.length ? `(${d.gifts.length})` : "";
    }
  } catch (e) {
    toast(e.message, true);
  }
}

function setView(next) {
  view = next;
  $("searchView").hidden = next !== "search";
  $("needsView").hidden = next !== "needs";
  $("tabSearch").classList.toggle("on", next === "search");
  $("tabNeeds").classList.toggle("on", next === "needs");
  refresh();
}

$("tabSearch").onclick = () => setView("search");
$("tabNeeds").onclick = () => setView("needs");

let timer;
$("q").addEventListener("input", () => { clearTimeout(timer); timer = setTimeout(refresh, 200); });

document.addEventListener("click", async (ev) => {
  const btn = ev.target.closest("[data-action=save]");
  if (!btn) return;
  const box = btn.closest("[data-gift]");
  const field = (name) => box.querySelector(`[data-f=${name}]`);
  const amount = field("amount").value;
  const body = {
    type: field("type").value,
    description: field("description").value,
    amount: amount === "" ? null : Number(amount),
  };
  const giver = field("giver_name");
  if (giver && giver.value.trim()) {
    body.giver_name = giver.value.trim();
    body.is_family = field("is_family").checked;
  }
  try {
    await api("/api/ledger/gifts/" + box.dataset.gift, { method: "PATCH", body });
    toast("Saved");
    refresh();
  } catch (e) {
    toast(e.message, true);
  }
});

setView("search");
