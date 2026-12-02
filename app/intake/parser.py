"""Rule-based parser: messy note text -> structured gift entries. (Person A)

Principle: never guess. If the giver or the contents can't be read from the note, the entry
is returned with giver_name=None / type='unknown' and a human-readable problem, so it lands
in the 'needs info' list instead of silently producing a wrong thank-you.

One note can hold several gifts ("Rahman uncle - dinner set, 2 sarees"): one entry per gift.
"""
import re
from typing import Optional

from app.shared.gifts import classify_gift, extract_amount, looks_like_gift

RELATIONS = [
    "uncle", "aunty", "auntie", "khala", "khalu", "mama", "mami", "chacha", "chachi",
    "fufu", "fufa", "dada", "dadi", "nana", "nani", "bhai", "bhaiya", "apu", "apa",
    "bhabi", "bhabhi", "vabi",
]

# (pattern, flag). Matched text is removed from the note and the flag recorded.
UNCERTAIN = [
    (r"did\s*n['’]?t\s+catch\s+(?:the\s+|his\s+|her\s+|their\s+)?names?", "missing_name"),
    (r"(?:could\s*n['’]?t|can['’]?t)\s+(?:catch|read|get)\s+(?:the\s+)?names?", "missing_name"),
    (r"(?:don['’]?t|do\s+not)\s+know\s+(?:who|the\s+name)", "missing_name"),
    (r"no\s+names?", "missing_name"),
    (r"no\s+card", "no_card"),
    (r"not\s+sure|unsure|unknown", "unsure"),
]

_SPLIT = re.compile(r"\s+[-–—]\s*|\s*[-–—]\s+|\s*[,;|]\s*")
_FAMILY_PLUS = re.compile(r"\s*(?:\+|&|\band\b|\bwith\b)\s*(?:his\s+|her\s+|their\s+)?family\b",
                          re.IGNORECASE)
_FAMILY_TAIL = re.compile(r"\s+family$", re.IGNORECASE)
_VAGUE = re.compile(
    r"^(?:the\s+)?(?:people|persons?|some|someone|somebody|couple|guests?|relatives?|"
    r"family|man|woman|lady|ladies|gentleman|folks)\b", re.IGNORECASE)
_BULLET = re.compile(r"^\s*(?:[-•*]|\d+[.)])\s+")
_QUOTES = " \t\"'“”‘’"


def _clean_segment(seg: str, flags: set) -> str:
    for pattern, flag in UNCERTAIN:
        if re.search(pattern, seg, re.IGNORECASE):
            flags.add(flag)
            seg = re.sub(pattern, " ", seg, flags=re.IGNORECASE)
    if "?" in seg:
        flags.add("unsure")
        seg = seg.replace("?", " ")
    return re.sub(r"\s+", " ", seg).strip(" -–—,;:.")


def _relation(name: str) -> Optional[str]:
    for token in name.lower().split():
        if token in RELATIONS:
            return token.capitalize()
    return None


def parse_note(text: str) -> list:
    """Parse ONE note into a list of entry dicts (one per gift)."""
    raw = text.strip(_QUOTES)
    flags: set = set()
    segments = [s for s in (_clean_segment(p, flags) for p in _SPLIT.split(raw)) if s]

    gift_segs = [s for s in segments if looks_like_gift(s)]
    giver_segs = [s for s in segments if not looks_like_gift(s)]
    if len(giver_segs) > 1:
        flags.add("check_giver")
    giver_text = " ".join(giver_segs) or None

    giver_name, giver_hint, is_family, relation = None, None, False, None
    if giver_text:
        if _FAMILY_PLUS.search(giver_text):
            is_family = True
            giver_text = _FAMILY_PLUS.sub("", giver_text).strip()
        elif _FAMILY_TAIL.search(giver_text) and len(giver_text.split()) > 1:
            is_family = True
            giver_text = _FAMILY_TAIL.sub("", giver_text).strip()
        if not giver_text or _VAGUE.match(giver_text) or "missing_name" in flags:
            giver_hint = giver_text or None      # "the people from Chittagong"
        else:
            giver_name = giver_text
            relation = _relation(giver_text)

    entries = []
    for seg in gift_segs or [None]:
        gift_type = classify_gift(seg)
        amount = extract_amount(seg) if gift_type == "cash" else None
        description = seg
        if gift_type == "cash":
            description = "envelope" if re.search(r"envelope", seg, re.I) else "cash"
        problems = []
        if not giver_name:
            problems.append("Giver unknown: add the name later")
        if gift_type == "unknown":
            problems.append("Contents unknown: add what was inside later")
        entries.append({
            "raw_text": raw,
            "giver_name": giver_name,
            "giver_hint": giver_hint,
            "is_family": is_family,
            "relation": relation,
            "type": gift_type,
            "description": description,
            "amount": amount,
            "flags": sorted(flags),
            "problems": problems,
            "needs_review": bool(problems or flags & {"unsure", "check_giver"}),
        })
    return entries


def parse_notes(text: str) -> list:
    """Parse many notes, one per line. Blank lines are skipped."""
    entries = []
    for line in text.splitlines():
        line = _BULLET.sub("", line).strip()
        if line.strip(_QUOTES):
            entries.extend(parse_note(line))
    return entries
