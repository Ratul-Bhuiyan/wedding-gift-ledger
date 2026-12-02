"""Person A's tests: notes -> entries."""
from app.intake import reader
from app.intake.parser import parse_note, parse_notes


def one(text):
    entries = parse_note(text)
    assert len(entries) == 1
    return entries[0]


def test_simple_note():
    e = one("Rahman uncle - dinner set")
    assert e["giver_name"] == "Rahman uncle"
    assert e["relation"] == "Uncle"
    assert e["type"] == "object" and e["description"] == "dinner set"
    assert not e["problems"]


def test_family_envelope():
    e = one("Shilpi khala + family, envelope")
    assert e["giver_name"] == "Shilpi khala"
    assert e["is_family"] is True
    assert e["type"] == "cash"
    assert e["amount"] is None            # unknown stays None, never 0


def test_unknown_giver_is_not_guessed():
    e = one("the people from Chittagong - 2 sarees, didnt catch name")
    assert e["giver_name"] is None
    assert e["giver_hint"] == "the people from Chittagong"
    assert e["type"] == "clothing" and e["description"] == "2 sarees"
    assert "missing_name" in e["flags"]
    assert any("Giver unknown" in p for p in e["problems"])


def test_box_without_card_has_nothing_known():
    e = one("big box, no card???")
    assert e["giver_name"] is None
    assert e["type"] == "unknown"
    assert e["description"] == "big box"
    assert len(e["problems"]) == 2


def test_cash_amount_read_when_written_down():
    assert one("Karim bhai - envelope 5000 tk")["amount"] == 5000


def test_two_gifts_in_one_note_make_two_entries():
    entries = parse_note("Rahman uncle - dinner set, 2 sarees")
    assert [e["description"] for e in entries] == ["dinner set", "2 sarees"]
    assert {e["giver_name"] for e in entries} == {"Rahman uncle"}


def test_multiline_with_bullets_and_quotes():
    text = '1. "Rahman uncle - dinner set"\n\n- "big box, no card???"\n'
    assert len(parse_notes(text)) == 2


def test_parse_endpoint_saves_nothing(client):
    r = client.post("/api/intake/parse", json={"text": "Rahman uncle - dinner set"})
    assert r.status_code == 200 and len(r.json()["entries"]) == 1
    assert client.get("/api/ledger/search").json()["results"] == []


def test_confirm_saves_entries(client):
    entries = client.post("/api/intake/parse",
                          json={"text": "Rahman uncle - dinner set\nbig box, no card???"}
                          ).json()["entries"]
    r = client.post("/api/intake/confirm", json={"entries": entries})
    assert r.json()["count"] == 2
    needs = client.get("/api/ledger/needs-info").json()["gifts"]
    assert len(needs) == 1 and needs[0]["description"] == "big box"


def test_photo_without_key_gives_clear_error(client, monkeypatch):
    monkeypatch.setattr("app.shared.config.GEMINI_API_KEY", "")
    r = client.post("/api/intake/photo", files={"file": ("n.jpg", b"123", "image/jpeg")})
    assert r.status_code == 503 and "GEMINI_API_KEY" in r.json()["detail"]


def test_photo_with_mocked_reader(client, monkeypatch):
    monkeypatch.setattr(reader, "read_note_image", lambda data, mime: "Rahman uncle - dinner set")
    r = client.post("/api/intake/photo", files={"file": ("n.jpg", b"123", "image/jpeg")})
    body = r.json()
    assert r.status_code == 200
    assert body["extracted_text"] == "Rahman uncle - dinner set"
    assert body["entries"][0]["giver_name"] == "Rahman uncle"
