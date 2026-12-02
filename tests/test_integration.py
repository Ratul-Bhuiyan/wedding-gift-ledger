"""The team's definition of done: the 4 sample notes end to end (docs/TEAM_GUIDE.md checklist)."""
from app.shared import store


def test_full_flow(client):
    # 1. paste the 4 notes exactly as written, review, confirm
    text = open("data/sample_notes.txt", encoding="utf-8").read()
    entries = client.post("/api/intake/parse", json={"text": text}).json()["entries"]
    assert len(entries) == 4
    assert client.post("/api/intake/confirm", json={"entries": entries}).json()["count"] == 4

    # 2. Rahman uncle gets a dinner-set message, and search "rahman" finds him
    results = client.get("/api/ledger/search", params={"q": "rahman"}).json()["results"]
    rahman = results[0]["household"]["id"]
    msg = client.post(f"/api/messages/{rahman}/draft", json={"language": "en"}).json()["draft_text"]
    assert "dinner set" in msg

    # 3. Shilpi khala + family gets a family message without any amount or money word
    shilpi = store.find_household_by_name("Shilpi khala")["id"]
    msg = client.post(f"/api/messages/{shilpi}/draft", json={"language": "en"}).json()["draft_text"]
    assert "Shilpi Khala and family" in msg and "money" not in msg.lower()

    # 4. Chittagong is blocked until a name is added, then the message mentions "2 sarees"
    needs = client.get("/api/ledger/needs-info").json()["gifts"]
    chat = next(g for g in needs if g["description"] == "2 sarees")
    assert chat["household_id"] is None
    client.patch(f"/api/ledger/gifts/{chat['id']}", json={"giver_name": "Mina Apu"})
    mina = store.find_household_by_name("Mina Apu")["id"]
    assert "2 sarees" in client.post(f"/api/messages/{mina}/draft",
                                     json={"language": "en"}).json()["draft_text"]

    # 5. Big box is blocked until giver AND contents are known
    box = next(g for g in client.get("/api/ledger/needs-info").json()["gifts"])
    assert box["missing"] == ["giver", "contents"]
    client.patch(f"/api/ledger/gifts/{box['id']}", json={"giver_name": "Karim Bhai"})
    karim = store.find_household_by_name("Karim Bhai")["id"]
    assert client.post(f"/api/messages/{karim}/draft", json={"language": "en"}).status_code == 409
    client.patch(f"/api/ledger/gifts/{box['id']}", json={"description": "rice cooker"})
    assert client.post(f"/api/messages/{karim}/draft", json={"language": "en"}).status_code == 200

    # 6. an amount remembered later shows in the ledger but never in the message
    gift = store.list_gifts(household_id=shilpi)[0]
    client.patch(f"/api/ledger/gifts/{gift['id']}", json={"amount": 5000})
    ledger = client.get("/api/ledger/search", params={"q": "shilpi"}).json()["results"][0]
    assert ledger["known_total"] == 5000
    text = client.post(f"/api/messages/{shilpi}/draft", json={"language": "en"}).json()["draft_text"]
    assert "5000" not in text

    # 7. tracker: everything drafted, nobody sent yet, nothing waiting
    counts = client.get("/api/messages/tracker").json()["counts"]
    assert counts == {"not_thanked": 0, "drafted": 4, "sent": 0, "waiting": 0,
                      "total": 4, "left": 4}
