"""The data layer every feature talks to. SHARED FILE: this is the contract.

Rules the whole team relies on:
  * amount is None when unknown. It is never 0 and never shown as 0.
  * A gift is 'complete' only when it has a household (the giver) AND known contents.
  * Changing a gift after a draft was written marks that draft stale.
Add new functions at the bottom if you need them, but do not change existing signatures.
"""
import re
from datetime import date, datetime
from typing import Optional

from app.shared import config, db
from app.shared.gifts import GIFT_TYPES, classify_gift

# ---------- helpers ----------


def now() -> str:
    return datetime.now().isoformat(timespec="seconds")


def normalize(name: str) -> str:
    """lowercase, no punctuation, single spaces. Used for matching names."""
    name = re.sub(r"[^\w\s]", " ", (name or "").lower())
    return re.sub(r"\s+", " ", name).strip()


def pretty_name(name: str) -> str:
    """'rahman uncle' -> 'Rahman Uncle'."""
    return " ".join(w[:1].upper() + w[1:] for w in (name or "").split())


def clean_amount(value) -> Optional[int]:
    """Unknown stays None. 0, negatives, blanks and junk all become None."""
    if value is None or value == "":
        return None
    try:
        n = int(str(value).replace(",", "").strip())
    except ValueError:
        return None
    return n if n > 0 else None


def compute_status(gift: dict) -> tuple:
    missing = []
    if not gift.get("household_id"):
        missing.append("giver")
    if gift.get("type", "unknown") == "unknown":
        missing.append("contents")
    return ("needs_info" if missing else "complete"), ",".join(missing)


# ---------- row -> dict ----------


def _household(conn, row) -> dict:
    d = dict(row)
    d["is_family"] = bool(d["is_family"])
    d["members"] = [
        r["name"] for r in conn.execute(
            "SELECT name FROM members WHERE household_id=? ORDER BY id", (d["id"],))
    ]
    d["label"] = d["display_name"] + (" + family" if d["is_family"] else "")
    return d


def _gift(row) -> dict:
    d = dict(row)
    d["amount_known"] = d["amount"] is not None
    d["missing"] = d["missing"].split(",") if d["missing"] else []
    return d


def _thanks(row) -> dict:
    d = dict(row)
    d["stale"] = bool(d["stale"])
    return d


# ---------- init ----------


def init_db() -> None:
    db.init_db()


# ---------- notes ----------


def create_note(raw_text: str, image_path: Optional[str] = None) -> int:
    with db.connect() as conn:
        cur = conn.execute(
            "INSERT INTO notes (raw_text, image_path) VALUES (?, ?)", (raw_text, image_path))
        return cur.lastrowid


# ---------- households ----------


def _ensure_thanks(conn, household_id: int) -> None:
    conn.execute("INSERT OR IGNORE INTO thanks (household_id, updated_at) VALUES (?, ?)",
                 (household_id, now()))


def create_household(display_name: str, relation: Optional[str] = None,
                     is_family: bool = False, members: Optional[list] = None) -> dict:
    display_name = pretty_name(display_name)
    members = members or [display_name]
    with db.connect() as conn:
        cur = conn.execute(
            "INSERT INTO households (display_name, relation, is_family) VALUES (?, ?, ?)",
            (display_name, relation, int(is_family)))
        hid = cur.lastrowid
        for m in members:
            conn.execute("INSERT INTO members (household_id, name) VALUES (?, ?)",
                         (hid, pretty_name(m)))
        _ensure_thanks(conn, hid)
        return _household(conn, conn.execute(
            "SELECT * FROM households WHERE id=?", (hid,)).fetchone())


def get_household(household_id: int) -> Optional[dict]:
    with db.connect() as conn:
        row = conn.execute("SELECT * FROM households WHERE id=?", (household_id,)).fetchone()
        return _household(conn, row) if row else None


def list_households() -> list:
    with db.connect() as conn:
        rows = conn.execute("SELECT * FROM households ORDER BY display_name").fetchall()
        return [_household(conn, r) for r in rows]


def find_household_by_name(name: str) -> Optional[dict]:
    """Exact match (ignoring case/punctuation) on the display name or any member name."""
    target = normalize(name)
    if not target:
        return None
    for h in list_households():
        names = [h["display_name"]] + h["members"]
        if any(normalize(n) == target for n in names):
            return h
    return None


def find_or_create_household(name: str, is_family: bool = False,
                             relation: Optional[str] = None) -> dict:
    found = find_household_by_name(name)
    if not found:
        return create_household(name, relation=relation, is_family=is_family)
    changes = {}
    if is_family and not found["is_family"]:
        changes["is_family"] = 1
    if relation and not found["relation"]:
        changes["relation"] = relation
    if changes:
        update_household(found["id"], **changes)
        found = get_household(found["id"])
    return found


def update_household(household_id: int, **fields) -> dict:
    allowed = {"display_name", "relation", "is_family"}
    bad = set(fields) - allowed
    if bad:
        raise ValueError(f"cannot update {sorted(bad)}")
    if "display_name" in fields:
        fields["display_name"] = pretty_name(fields["display_name"])
    if "is_family" in fields:
        fields["is_family"] = int(bool(fields["is_family"]))
    with db.connect() as conn:
        for key, value in fields.items():
            conn.execute(f"UPDATE households SET {key}=? WHERE id=?", (value, household_id))
        row = conn.execute("SELECT * FROM households WHERE id=?", (household_id,)).fetchone()
        if row is None:
            raise KeyError(household_id)
        return _household(conn, row)


def add_member(household_id: int, name: str) -> dict:
    name = pretty_name(name)
    with db.connect() as conn:
        exists = conn.execute(
            "SELECT 1 FROM members WHERE household_id=? AND lower(name)=lower(?)",
            (household_id, name)).fetchone()
        if not exists:
            conn.execute("INSERT INTO members (household_id, name) VALUES (?, ?)",
                         (household_id, name))
    return get_household(household_id)


# ---------- gifts ----------


def add_gift(household_id: Optional[int] = None, note_id: Optional[int] = None,
             giver_hint: Optional[str] = None, type: Optional[str] = None,
             description: Optional[str] = None, amount=None,
             wedding_name: Optional[str] = None, wedding_date: Optional[str] = None) -> dict:
    description = (description or "").strip() or None
    if not type or type == "unknown":
        type = classify_gift(description)
    if type not in GIFT_TYPES:
        raise ValueError(f"bad gift type {type!r}")
    gift = {"household_id": household_id, "type": type}
    status, missing = compute_status(gift)
    with db.connect() as conn:
        cur = conn.execute(
            """INSERT INTO gifts (household_id, note_id, giver_hint, type, description, amount,
                                  wedding_name, wedding_date, status, missing)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (household_id, note_id, giver_hint, type, description, clean_amount(amount),
             wedding_name or config.WEDDING_NAME,
             wedding_date or config.WEDDING_DATE or date.today().isoformat(),
             status, missing))
        if household_id:
            _ensure_thanks(conn, household_id)
            _mark_stale(conn, household_id)
        return _gift(conn.execute("SELECT * FROM gifts WHERE id=?", (cur.lastrowid,)).fetchone())


def get_gift(gift_id: int) -> Optional[dict]:
    with db.connect() as conn:
        row = conn.execute("SELECT * FROM gifts WHERE id=?", (gift_id,)).fetchone()
        return _gift(row) if row else None


def list_gifts(household_id: Optional[int] = None, status: Optional[str] = None,
               unassigned: bool = False) -> list:
    sql, args = "SELECT * FROM gifts WHERE 1=1", []
    if household_id is not None:
        sql += " AND household_id=?"
        args.append(household_id)
    if unassigned:
        sql += " AND household_id IS NULL"
    if status:
        sql += " AND status=?"
        args.append(status)
    sql += " ORDER BY id"
    with db.connect() as conn:
        return [_gift(r) for r in conn.execute(sql, args).fetchall()]


def update_gift(gift_id: int, **fields) -> dict:
    """Change household_id / type / description / amount / giver_hint. Re-checks status."""
    allowed = {"household_id", "type", "description", "amount", "giver_hint"}
    bad = set(fields) - allowed
    if bad:
        raise ValueError(f"cannot update {sorted(bad)}")
    with db.connect() as conn:
        row = conn.execute("SELECT * FROM gifts WHERE id=?", (gift_id,)).fetchone()
        if row is None:
            raise KeyError(gift_id)
        cur = dict(row)
        new = dict(cur)
        if "description" in fields:
            new["description"] = (fields["description"] or "").strip() or None
        if "amount" in fields:
            new["amount"] = clean_amount(fields["amount"])
        for key in ("household_id", "type", "giver_hint"):
            if key in fields:
                new[key] = fields[key]
        if new["type"] not in GIFT_TYPES:
            raise ValueError(f"bad gift type {new['type']!r}")
        if new["type"] == "unknown" and new["description"]:
            new["type"] = classify_gift(new["description"])
        new["status"], new["missing"] = compute_status(new)
        conn.execute(
            """UPDATE gifts SET household_id=?, type=?, description=?, amount=?, giver_hint=?,
                                status=?, missing=? WHERE id=?""",
            (new["household_id"], new["type"], new["description"], new["amount"],
             new["giver_hint"], new["status"], new["missing"], gift_id))
        for hid in {cur["household_id"], new["household_id"]} - {None}:
            _ensure_thanks(conn, hid)
            _mark_stale(conn, hid)
        return _gift(conn.execute("SELECT * FROM gifts WHERE id=?", (gift_id,)).fetchone())


# ---------- thanks ----------


def _mark_stale(conn, household_id: int) -> None:
    conn.execute("UPDATE thanks SET stale=1 WHERE household_id=? AND status='drafted'",
                 (household_id,))


def get_thanks(household_id: int) -> dict:
    with db.connect() as conn:
        _ensure_thanks(conn, household_id)
        return _thanks(conn.execute(
            "SELECT * FROM thanks WHERE household_id=?", (household_id,)).fetchone())


def set_thanks(household_id: int, status: str, language: str,
               draft_text: Optional[str], stale: bool = False) -> dict:
    if status not in ("not_thanked", "drafted", "sent"):
        raise ValueError(f"bad thanks status {status!r}")
    if language not in ("en", "bn"):
        raise ValueError(f"bad language {language!r}")
    with db.connect() as conn:
        _ensure_thanks(conn, household_id)
        conn.execute(
            """UPDATE thanks SET status=?, language=?, draft_text=?, stale=?, updated_at=?
               WHERE household_id=?""",
            (status, language, draft_text, int(stale), now(), household_id))
        return _thanks(conn.execute(
            "SELECT * FROM thanks WHERE household_id=?", (household_id,)).fetchone())
