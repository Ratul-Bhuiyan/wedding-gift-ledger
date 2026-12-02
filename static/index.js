nav("index");

(async () => {
  try {
    const { counts } = await api("/api/messages/tracker");
    const stat = (n, label) => `<div class="stat"><b>${n}</b>${label}</div>`;
    document.getElementById("stats").innerHTML =
      stat(counts.total, "guests") + stat(counts.sent, "thanked") +
      stat(counts.left, "still to thank") + stat(counts.waiting, "waiting for info");
  } catch (e) {
    toast(e.message, true);
  }
})();
