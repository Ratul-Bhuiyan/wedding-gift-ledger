"""Ledger API (Person B): history per household, search, and filling in gaps later.

Amounts are shown here (the family needs them for future gifts) and ONLY here.
Thank-you messages never read them.
"""
from typing import Optional

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.ledger.search import search_households
from app.shared import store

router = APIRouter(prefix="/api/ledger", tags=["ledger"])


def _entry(household: dict) -> dict:
    gifts = store.list_gifts(household_id=household["id"])
    known = [g["amount"] for g in gifts if g["amount_known"]]
    return {
        "household": household,
        "gifts": gifts,
        # sum of the amounts we know about; None (not 0) when we know none
        "known_total": sum(known) if known else None,
        "unknown_amounts": sum(1 for g in gifts if g["type"] == "cash" and not g["amount_known"]),
    }


@router.get("/search")
def search(q: str = ""):
    """Empty q lists everyone (A-Z). Otherwise fuzzy search by any family member's name."""
    if not q.strip():
        return {"results": [{**_entry(h), "score": None, "matched_on": None}
                            for h in store.list_households()]}
    return {"results": [{**_entry(r["household"]), "score": r["score"],
                         "matched_on": r["matched_on"]} for r in search_households(q)]}


@router.get("/households/{household_id}")
def household(household_id: int):
    h = store.get_household(household_id)
    if not h:
        raise HTTPException(404, "No such household")
    return _entry(h)


@router.get("/needs-info")
def needs_info():
    """Every gift still missing its giver and/or its contents."""
    out = []
    for g in store.list_gifts(status="needs_info"):
        h = store.get_household(g["household_id"]) if g["household_id"] else None
        out.append({**g, "household_label": h["label"] if h else None})
    return {"gifts": out}


class GiftPatch(BaseModel):
    giver_name: Optional[str] = None     # assigns / creates the household
    is_family: Optional[bool] = None
    relation: Optional[str] = None
    type: Optional[str] = None           # object | clothing | cash | unknown
    description: Optional[str] = None
    amount: Optional[int] = None         # send null to clear


@router.patch("/gifts/{gift_id}")
def patch_gift(gift_id: int, body: GiftPatch):
    """Fill in what was learned later: name, contents, amount. Only sent fields change."""
    sent = body.model_dump(exclude_unset=True)
    if store.get_gift(gift_id) is None:
        raise HTTPException(404, "No such gift")
    fields = {k: sent[k] for k in ("type", "description", "amount") if k in sent}
    name = (sent.get("giver_name") or "").strip()
    if name:
        h = store.find_or_create_household(
            name, is_family=bool(sent.get("is_family")), relation=sent.get("relation"))
        fields["household_id"] = h["id"]
    try:
        gift = store.update_gift(gift_id, **fields)
    except ValueError as exc:
        raise HTTPException(422, str(exc))
    return {"gift": gift}
