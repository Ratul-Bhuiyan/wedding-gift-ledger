// Person A: intake screen.
nav("intake");
const $ = (id) => document.getElementById(id);
let entries = [];
let imageName = null;

$("photo").addEventListener("change", (e) => {
  const file = e.target.files[0];
  $("readPhoto").disabled = !file;
  if (file) {
    $("preview").src = URL.createObjectURL(file);
    $("previewWrap").hidden = false;
  }
});

$("readPhoto").onclick = async () => {
  const file = $("photo").files[0];
  if (!file) return;
  const form = new FormData();
  form.append("file", file);
  $("readPhoto").disabled = true;
  $("readPhoto").textContent = "Reading...";
  try {
    const data = await api("/api/intake/photo", { method: "POST", body: form });
    $("text").value = data.extracted_text;
    imageName = data.image_name;
    render(data.entries);
    toast("Photo read. Check the text against the photo before saving.");
  } catch (e) {
    toast(e.message, true);
  } finally {
    $("readPhoto").disabled = false;
    $("readPhoto").textContent = "Read photo";
  }
};

$("parse").onclick = async () => {
  try {
    const data = await api("/api/intake/parse", { method: "POST", body: { text: $("text").value } });
    if (!data.entries.length) return toast("No notes found. Type at least one line.", true);
    render(data.entries);
  } catch (e) {
    toast(e.message, true);
  }
};

$("sample").onclick = () => {
  $("text").value = [
    "Rahman uncle - dinner set",
    "Shilpi khala + family, envelope",
    "the people from Chittagong - 2 sarees, didnt catch name",
    "big box, no card???",
  ].join("\n");
};

function render(list) {
  entries = list;
  $("review").hidden = false;
  $("rows").innerHTML = list.map((e, i) => `
    <tr>
      <td>${esc(e.raw_text)}<br>${e.problems.map((p) => `<span class="chip">${esc(p)}</span>`).join("")}
        ${e.flags.includes("unsure") ? '<span class="chip">Not sure: please check</span>' : ""}</td>
      <td><input data-i="${i}" data-k="giver_name" value="${esc(e.giver_name || "")}"
                 placeholder="${esc(e.giver_hint || "unknown")}"></td>
      <td><input type="checkbox" data-i="${i}" data-k="is_family" ${e.is_family ? "checked" : ""}></td>
      <td><select data-i="${i}" data-k="type">${typeOptions(e.type)}</select></td>
      <td><input data-i="${i}" data-k="description" value="${esc(e.description || "")}"></td>
      <td><input type="number" min="1" style="width:100px" data-i="${i}" data-k="amount"
                 value="${e.amount ?? ""}" placeholder="unknown"></td>
    </tr>`).join("");
}

$("rows").addEventListener("input", (ev) => {
  const t = ev.target;
  if (!t.dataset.k) return;
  const entry = entries[+t.dataset.i];
  if (t.type === "checkbox") entry[t.dataset.k] = t.checked;
  else if (t.dataset.k === "amount") entry.amount = t.value === "" ? null : Number(t.value);
  else entry[t.dataset.k] = t.value;
});

$("save").onclick = async () => {
  const payload = entries.map((e) => ({
    raw_text: e.raw_text,
    giver_name: (e.giver_name || "").trim() || null,
    giver_hint: e.giver_hint || null,
    is_family: !!e.is_family,
    relation: e.relation || null,
    type: e.type,
    description: (e.description || "").trim() || null,
    amount: e.amount || null,
    image_name: imageName,
  }));
  try {
    const data = await api("/api/intake/confirm", { method: "POST", body: { entries: payload } });
    toast(`Saved ${data.count} gifts.`);
    $("review").hidden = true;
    $("text").value = "";
    entries = [];
    imageName = null;
  } catch (e) {
    toast(e.message, true);
  }
};
