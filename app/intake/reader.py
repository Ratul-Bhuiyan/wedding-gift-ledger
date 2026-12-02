"""Photo -> text using the Google Gemini free tier. (Person A)

Everything that talks to Google lives in this one file, so it can be swapped for another reader
(EasyOCR, a local model) without touching the rest of the app. The returned text is only ever a
DRAFT: the review screen shows it next to the photo and a human confirms before anything is saved.

Privacy: on the free tier Google may use submitted data to improve its products. Use fake names
for the public demo and mention this in the report.
"""
import base64

import httpx

from app.shared import config

PROMPT = (
    "These are handwritten notes taken while wedding gifts were opened. Transcribe them exactly "
    "as written, one note per line. Do not fix spelling, do not add or guess anything, and do "
    "not add commentary. If a word is unreadable, write [?] in its place."
)

URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"


class ReaderUnavailable(Exception):
    """Photo reading can't run right now (no key, quota hit, network). Typed notes still work."""


def read_note_image(data: bytes, mime_type: str = "image/jpeg") -> str:
    if not config.GEMINI_API_KEY:
        raise ReaderUnavailable("No GEMINI_API_KEY set. Type or paste the notes instead.")
    payload = {"contents": [{"parts": [
        {"text": PROMPT},
        {"inline_data": {"mime_type": mime_type, "data": base64.b64encode(data).decode()}},
    ]}]}
    try:
        resp = httpx.post(URL.format(model=config.GEMINI_MODEL), json=payload, timeout=60,
                          headers={"x-goog-api-key": config.GEMINI_API_KEY})
    except httpx.HTTPError as exc:
        raise ReaderUnavailable(f"Could not reach Google: {exc}") from exc
    if resp.status_code == 429:
        raise ReaderUnavailable("Free-tier limit reached. Wait a minute or type the notes.")
    if resp.status_code != 200:
        raise ReaderUnavailable(f"Google returned {resp.status_code}: {resp.text[:200]}")
    try:
        parts = resp.json()["candidates"][0]["content"]["parts"]
        return "".join(p.get("text", "") for p in parts).strip()
    except (KeyError, IndexError, ValueError) as exc:
        raise ReaderUnavailable("Google returned no text for this photo.") from exc
