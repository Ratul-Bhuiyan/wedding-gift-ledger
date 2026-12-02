"""Person C's tests: messages and tracking. The no-money rule is the most important test here."""
import pytest

from app.messages import service
from app.messages.guard import MoneyMentioned, assert_no_money
from app.shared import store


def hid(name):
    return store.find_household_by_name(name)["id"]


def test_dinner_set_message_names_the_gift(seeded):
    t = seeded.post(f"/api/messages/{hid('Rahman uncle')}/draft", json={"language": "en"}).json()
    assert "dinner set" in t["draft_text"] and "Dear Rahman Uncle," in t["draft_text"]
    assert t["status"] == "drafted"


def test_family_message_addresses_the_family(seeded):
    t = seeded.post(f"/api/messages/{hid('Shilpi khala')}/draft", json={"language": "en"}).json()
    assert "Dear Shilpi Khala and family," in t["draft_text"]


@pytest.mark.parametrize("language", ["en", "bn"])
def test_envelope_message_never_mentions_money_even_when_amount_known(seeded, language):
    h = hid("Shilpi khala")
    gift = store.list_gifts(household_id=h)[0]
    store.update_gift(gift["id"], amount=5000, description="envelope 5000 tk")
    text = seeded.post(f"/api/messages/{h}/draft", json={"language": language}).json()["draft_text"]
    assert "5000" not in text and "৫০০০" not in text
    for word in ("tk", "taka", "money", "cash", "envelope", "টাকা", "নগদ"):
        assert word not in text.lower()


def test_gift_view_never_contains_amount():
    view = service.gift_view({"type": "cash", "description": "envelope 5000", "amount": 5000})
    assert "amount" not in view and view["description"] is None
    view = service.gift_view({"type": "object", "description": "vase", "amount": 800})
    assert "amount" not in view


def test_object_with_estimated_value_does_not_leak_value(seeded):
    h = hid("Rahman uncle")
    store.update_gift(store.list_gifts(household_id=h)[0]["id"], amount=7500)
    text = seeded.post(f"/api/messages/{h}/draft", json={"language": "en"}).json()["draft_text"]
    assert "7500" not in text and "7,500" not in text


def test_bangla_message_uses_glossary(seeded):
    text = seeded.post(f"/api/messages/{hid('Rahman uncle')}/draft",
                       json={"language": "bn"}).json()["draft_text"]
    assert "ডিনার সেট" in text and "প্রিয় Rahman Uncle," in text


def test_waiting_households_get_no_message(seeded):
    seeded.patch("/api/ledger/gifts/4", json={"giver_name": "Karim Bhai"})   # box: still no contents
    r = seeded.post(f"/api/messages/{hid('Karim bhai')}/draft", json={"language": "en"})
    assert r.status_code == 409
    assert store.get_thanks(hid("Karim bhai"))["draft_text"] is None


def test_unidentified_gifts_are_in_tracker_as_waiting(seeded):
    data = seeded.get("/api/messages/tracker").json()
    assert len(data["unidentified"]) == 2
    assert data["counts"]["waiting"] == 2
    assert data["counts"]["total"] == 4 and data["counts"]["left"] == 4


def test_status_flow(seeded):
    h = hid("Rahman uncle")
    assert seeded.post(f"/api/messages/{h}/sent").status_code == 409     # no draft yet
    seeded.post(f"/api/messages/{h}/draft", json={"language": "en"})
    assert seeded.get("/api/messages/tracker").json()["counts"]["drafted"] == 1
    seeded.post(f"/api/messages/{h}/sent")
    counts = seeded.get("/api/messages/tracker").json()["counts"]
    assert counts["sent"] == 1 and counts["left"] == 3
    seeded.post(f"/api/messages/{h}/reset")
    assert seeded.get("/api/messages/tracker").json()["counts"]["sent"] == 0


def test_draft_goes_stale_when_info_changes(seeded):
    h = hid("Rahman uncle")
    seeded.post(f"/api/messages/{h}/draft", json={"language": "en"})
    gift = store.list_gifts(household_id=h)[0]
    seeded.patch(f"/api/ledger/gifts/{gift['id']}", json={"description": "dinner set (12 piece)"})
    row = next(r for r in seeded.get("/api/messages/tracker").json()["households"]
               if r["household"]["id"] == h)
    assert row["stale"] is True
    seeded.post(f"/api/messages/{h}/draft", json={"language": "en"})        # regenerate
    row = next(r for r in seeded.get("/api/messages/tracker").json()["households"]
               if r["household"]["id"] == h)
    assert row["stale"] is False and "12 piece" in row["draft_text"]


def test_editing_a_draft_to_include_money_is_rejected(seeded):
    h = hid("Rahman uncle")
    seeded.post(f"/api/messages/{h}/draft", json={"language": "en"})
    r = seeded.put(f"/api/messages/{h}/draft", json={"text": "Thanks for the 5000 tk!"})
    assert r.status_code == 422
    assert seeded.put(f"/api/messages/{h}/draft", json={"text": "Thanks so much!"}).status_code == 200


def test_money_in_an_object_description_blocks_the_draft(seeded):
    h = hid("Rahman uncle")
    store.update_gift(store.list_gifts(household_id=h)[0]["id"], description="dinner set 3000 taka")
    assert seeded.post(f"/api/messages/{h}/draft", json={"language": "en"}).status_code == 422


@pytest.mark.parametrize("text", ["5000 tk", "৳500", "$20", "some money", "1000/-", "২০০ টাকা"])
def test_guard_catches_money_words(text):
    with pytest.raises(MoneyMentioned):
        assert_no_money(f"thanks for {text}")


def test_guard_allows_normal_text():
    assert_no_money("Thank you for the 2 sarees and the dinner set")
