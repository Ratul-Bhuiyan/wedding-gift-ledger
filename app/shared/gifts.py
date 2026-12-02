"""Gift vocabulary shared by intake (parsing) and the store (re-classifying after edits).
SHARED FILE: add words freely, but keep function signatures unchanged."""
import re
from typing import Optional

GIFT_TYPES = ("object", "clothing", "cash", "unknown")

CASH_WORDS = ["envelope", "cash", "money", "taka", "cheque"]
CLOTHING_WORDS = [
    "saree", "sari", "panjabi", "punjabi", "shirt", "dress", "shawl", "lehenga",
    "kurta", "kurti", "three piece", "three-piece", "salwar", "thaan", "fabric",
]
OBJECT_WORDS = [
    "set", "vase", "cooker", "blender", "oven", "clock", "watch", "lamp", "bedsheet",
    "bed sheet", "curtain", "towel", "pot", "pan", "plate", "glass", "bowl", "jug",
    "showpiece", "painting", "fan", "iron", "kettle", "toaster", "fridge", "microwave",
    "mixer", "cutlery", "flask", "perfume", "jewellery", "jewelry", "necklace", "ring",
    "bracelet", "earring", "gold", "book", "frame", "mug", "tray", "carpet", "blanket",
]
# Containers: they look like a gift but say nothing about what is inside.
CONTAINER_WORDS = ["box", "packet", "parcel", "bag", "package", "hamper"]


def _rx(words):
    body = "|".join(re.escape(w) for w in sorted(words, key=len, reverse=True))
    return re.compile(r"\b(?:%s)(?:s|es)?\b" % body, re.IGNORECASE)


_CASH = _rx(CASH_WORDS)
_CLOTHING = _rx(CLOTHING_WORDS)
_OBJECT = _rx(OBJECT_WORDS)
_CONTAINER = _rx(CONTAINER_WORDS)


def looks_like_gift(text: str) -> bool:
    """True if the text names a gift (or a container that holds one)."""
    return bool(_CASH.search(text) or _CLOTHING.search(text)
                or _OBJECT.search(text) or _CONTAINER.search(text))


def classify_gift(text: Optional[str]) -> str:
    """Return object | clothing | cash | unknown. A bare 'big box' is unknown."""
    if not text:
        return "unknown"
    if _CASH.search(text):
        return "cash"
    if _CLOTHING.search(text):
        return "clothing"
    if _OBJECT.search(text):
        return "object"
    return "unknown"


_AMOUNT = re.compile(r"(?<![\w.])(\d[\d,]*)\s*(?:/-|tk|taka|bdt|৳)?", re.IGNORECASE)


def extract_amount(text: Optional[str]) -> Optional[int]:
    """First positive number in a cash note, else None. Never returns 0."""
    if not text:
        return None
    m = _AMOUNT.search(text)
    if not m:
        return None
    value = int(m.group(1).replace(",", ""))
    return value if value > 0 else None
