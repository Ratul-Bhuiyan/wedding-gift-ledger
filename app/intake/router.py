"""Intake API (Person A): notes (typed or photo) -> reviewed entries -> saved gifts.

Flow:  /photo (optional) -> /parse -> human edits on the review screen -> /confirm
Nothing is saved until /confirm.
"""
import uuid
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, File, HTTPException, UploadFile
from pydantic import BaseModel

from app.intake import reader
from app.intake.parser import parse_notes
from app.shared import config, store

router = APIRouter(prefix="/api/intake", tags=["intake"])


class ParseIn(BaseModel):
    text: str


class EntryIn(BaseModel):
    raw_text: str
    giver_name: Optional[str] = None
    giver_hint: Optional[str] = None
    is_family: bool = False
    relation: Optional[str] = None
    type: str = "unknown"
    description: Optional[str] = None
    amount: Optional[int] = None
    image_name: Optional[str] = None


class ConfirmIn(BaseModel):
    entries: list[EntryIn]


@router.post("/parse")
def parse(body: ParseIn):
    """Preview only: nothing is saved."""
    return {"entries": parse_notes(body.text)}


@router.post("/photo")
async def photo(file: UploadFile = File(...)):
    """Read a photo of notes. Returns the text for the review screen, saves nothing."""
    data = await file.read()
    if not data:
        raise HTTPException(400, "Empty file.")
    if not (file.content_type or "").startswith("image/"):
        raise HTTPException(400, "Please upload an image.")
    try:
        text = reader.read_note_image(data, file.content_type)
    except reader.ReaderUnavailable as exc:
        raise HTTPException(503, str(exc))
    suffix = Path(file.filename or "note.jpg").suffix or ".jpg"
    image_name = f"{uuid.uuid4().hex}{suffix}"
    config.UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    (config.UPLOAD_DIR / image_name).write_bytes(data)
    return {"extracted_text": text, "image_name": image_name,
            "entries": parse_notes(text)}


@router.post("/confirm")
def confirm(body: ConfirmIn):
    """Save reviewed entries. Entries without a giver name stay in the 'needs info' list."""
    saved = []
    for e in body.entries:
        note_id = store.create_note(e.raw_text, e.image_name)
        household_id = None
        if e.giver_name and e.giver_name.strip():
            household = store.find_or_create_household(
                e.giver_name, is_family=e.is_family, relation=e.relation)
            household_id = household["id"]
        gift = store.add_gift(household_id=household_id, note_id=note_id,
                              giver_hint=e.giver_hint, type=e.type,
                              description=e.description, amount=e.amount)
        saved.append(gift)
    return {"saved": saved, "count": len(saved)}
