"""Messages API (Person C): drafts, review, and who has / hasn't been thanked."""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.messages import service
from app.messages.guard import MoneyMentioned
from app.shared import store

router = APIRouter(prefix="/api/messages", tags=["messages"])


class DraftIn(BaseModel):
    language: str = "en"      # en | bn


class TextIn(BaseModel):
    text: str


def _must_exist(household_id: int) -> None:
    if store.get_household(household_id) is None:
        raise HTTPException(404, "No such household")


@router.get("/tracker")
def tracker():
    return service.tracker()


@router.post("/draft-all")
def draft_all(body: DraftIn):
    """Draft every ready household that has no draft yet. Waiting ones are skipped."""
    drafted, skipped = [], []
    for row in service.tracker()["households"]:
        hid = row["household"]["id"]
        if row["status"] == "waiting":
            skipped.append(hid)
        elif row["status"] == "not_thanked":
            service.generate_draft(hid, body.language)
            drafted.append(hid)
    return {"drafted": drafted, "skipped_waiting": skipped}


@router.post("/{household_id}/draft")
def draft(household_id: int, body: DraftIn):
    _must_exist(household_id)
    if body.language not in ("en", "bn"):
        raise HTTPException(422, "language must be 'en' or 'bn'")
    try:
        return service.generate_draft(household_id, body.language)
    except service.NotReady as exc:
        raise HTTPException(409, f"Can't write this message yet: {exc}")
    except MoneyMentioned as exc:
        raise HTTPException(422, str(exc))


@router.put("/{household_id}/draft")
def edit(household_id: int, body: TextIn):
    _must_exist(household_id)
    try:
        return service.edit_draft(household_id, body.text)
    except MoneyMentioned as exc:
        raise HTTPException(422, str(exc))


@router.post("/{household_id}/sent")
def sent(household_id: int):
    _must_exist(household_id)
    try:
        return service.mark_sent(household_id)
    except service.NotReady as exc:
        raise HTTPException(409, str(exc))


@router.post("/{household_id}/reset")
def reset(household_id: int):
    _must_exist(household_id)
    return service.reset(household_id)
