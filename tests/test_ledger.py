"""Person B's tests: ledger, search, filling in gaps."""


def search(client, q):
    return [r["household"]["display_name"] for r in
            client.get("/api/ledger/search", params={"q": q}).json()["results"]]


def test_search_finds_by_partial_and_misspelled_name(seeded):
    assert "Rahman Uncle" in search(seeded, "rahman")
    assert "Rahman Uncle" in search(seeded, "rahm")
    assert "Rahman Uncle" in search(seeded, "Rahman uncle")
    assert "Rahman Uncle" in search(seeded, "rahmaan")      # typo
    assert "Shilpi Khala" in search(seeded, "shilpi")


def test_search_finds_family_member_by_own_name(seeded):
    from app.shared import store
    h = store.find_household_by_name("Shilpi khala")
    store.add_member(h["id"], "Tanvir")
    assert "Shilpi Khala" in search(seeded, "tanvir")


def test_search_unrelated_name_finds_nothing(seeded):
    assert search(seeded, "zzzzqq") == []


def test_empty_search_lists_everyone(seeded):
    assert set(search(seeded, "")) == {"Rahman Uncle", "Shilpi Khala"}


def test_unknown_amount_is_null_not_zero(seeded):
    res = seeded.get("/api/ledger/search", params={"q": "shilpi"}).json()["results"][0]
    gift = res["gifts"][0]
    assert gift["amount"] is None and gift["amount_known"] is False
    assert res["known_total"] is None and res["unknown_amounts"] == 1


def test_add_envelope_amount_later(seeded):
    gift = seeded.get("/api/ledger/search", params={"q": "shilpi"}).json()["results"][0]["gifts"][0]
    r = seeded.patch(f"/api/ledger/gifts/{gift['id']}", json={"amount": 5000})
    assert r.json()["gift"]["amount"] == 5000
    res = seeded.get("/api/ledger/search", params={"q": "shilpi"}).json()["results"][0]
    assert res["known_total"] == 5000 and res["unknown_amounts"] == 0


def test_zero_amount_is_stored_as_unknown(seeded):
    gift = seeded.get("/api/ledger/search", params={"q": "shilpi"}).json()["results"][0]["gifts"][0]
    r = seeded.patch(f"/api/ledger/gifts/{gift['id']}", json={"amount": 0})
    assert r.json()["gift"]["amount"] is None


def test_identify_the_chittagong_people_later(seeded):
    needs = seeded.get("/api/ledger/needs-info").json()["gifts"]
    assert len(needs) == 2
    chittagong = next(g for g in needs if g["description"] == "2 sarees")
    assert chittagong["missing"] == ["giver"]
    r = seeded.patch(f"/api/ledger/gifts/{chittagong['id']}", json={"giver_name": "Mina Apu"})
    assert r.json()["gift"]["status"] == "complete"
    assert "Mina Apu" in search(seeded, "mina")
    assert len(seeded.get("/api/ledger/needs-info").json()["gifts"]) == 1


def test_big_box_needs_giver_and_contents(seeded):
    box = next(g for g in seeded.get("/api/ledger/needs-info").json()["gifts"]
               if g["description"] == "big box")
    assert box["missing"] == ["giver", "contents"]
    r = seeded.patch(f"/api/ledger/gifts/{box['id']}",
                     json={"giver_name": "Karim Bhai", "description": "rice cooker"})
    assert r.json()["gift"]["status"] == "complete"
    assert r.json()["gift"]["type"] == "object"


def test_patch_missing_gift_404(client):
    assert client.patch("/api/ledger/gifts/999", json={"amount": 5}).status_code == 404
