"""Thank-you logic (Person C): readiness, drafting, status tracking.

THE NO-MONEY RULE LIVES HERE: gift_view() is the only way gift data reaches a template, and it
copies type + description only. The amount never leaves this function's input.
"""
from app.messages import templates
from app.messages.guard import assert_no_money
from app.shared import store


class NotReady(Exception):
    """The household can't be thanked yet (missing giver or contents)."""


def gift_view(gift: dict) -> dict:
    """What a template is allowed to see. No amount. For cash, no description either, so a
    description like 'envelope 5000' can never reach the text."""
    view = {"type": gift["type"], "description": None}
    if gift["type"] != "cash":
        view["description"] = gift["description"]
    return view


def readiness(household_id: int) -> tuple:
    """(ready, reason). Ready = has gifts and every gift is complete."""
    gifts = store.list_gifts(household_id=household_id)
    if not gifts:
        return False, "No gifts recorded"
    incomplete = [g for g in gifts if g["status"] != "complete"]
    if incomplete:
        return False, "Waiting for gift contents"
    return True, ""


def generate_draft(household_id: int, language: str = "en") -> dict:
    household = store.get_household(household_id)
    if household is None:
        raise KeyError(household_id)
    ready, reason = readiness(household_id)
    if not ready:
        raise NotReady(reason)
    views = [gift_view(g) for g in store.list_gifts(household_id=household_id)]
    text = templates.render(language, household["display_name"], household["is_family"], views)
    assert_no_money(text)
    return store.set_thanks(household_id, "drafted", language, text, stale=False)


def edit_draft(household_id: int, text: str) -> dict:
    assert_no_money(text)
    current = store.get_thanks(household_id)
    return store.set_thanks(household_id, "drafted", current["language"], text, stale=False)


def mark_sent(household_id: int) -> dict:
    current = store.get_thanks(household_id)
    if not current["draft_text"]:
        raise NotReady("Write a draft first")
    return store.set_thanks(household_id, "sent", current["language"], current["draft_text"],
                            stale=False)


def reset(household_id: int) -> dict:
    current = store.get_thanks(household_id)
    return store.set_thanks(household_id, "not_thanked", current["language"],
                            current["draft_text"], stale=current["stale"])


def tracker() -> dict:
    """Everyone with their thanks status, plus gifts whose giver is still unknown."""
    rows = []
    for h in store.list_households():
        gifts = store.list_gifts(household_id=h["id"])
        if not gifts:
            continue
        ready, reason = readiness(h["id"])
        thanks = store.get_thanks(h["id"])
        status = thanks["status"] if ready else "waiting"
        rows.append({
            "household": h,
            "status": status,
            "reason": reason,
            "language": thanks["language"],
            "draft_text": thanks["draft_text"],
            "stale": thanks["stale"],
            "gifts": [{"type": g["type"], "description": g["description"]} for g in gifts],
        })
    unidentified = [{"id": g["id"], "giver_hint": g["giver_hint"], "type": g["type"],
                     "description": g["description"]}
                    for g in store.list_gifts(unassigned=True)]
    counts = {"not_thanked": 0, "drafted": 0, "sent": 0, "waiting": len(unidentified)}
    for r in rows:
        counts[r["status"]] += 1
    counts["total"] = len(rows) + len(unidentified)
    counts["left"] = counts["total"] - counts["sent"]
    return {"counts": counts, "households": rows, "unidentified": unidentified}
