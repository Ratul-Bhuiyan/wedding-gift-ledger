"""Load the 4 sample notes from the assignment through the same code path the app uses.

    python -m app.seed          # add the samples to the database
    python -m app.seed --reset  # wipe the database first
"""
import sys

from app.intake.parser import parse_notes
from app.shared import config, store


def seed(reset: bool = False) -> int:
    if reset and config.DB_PATH.exists():
        config.DB_PATH.unlink()
    store.init_db()
    text = (config.BASE_DIR / "data" / "sample_notes.txt").read_text(encoding="utf-8")
    count = 0
    for e in parse_notes(text):
        note_id = store.create_note(e["raw_text"])
        household_id = None
        if e["giver_name"]:
            household_id = store.find_or_create_household(
                e["giver_name"], is_family=e["is_family"], relation=e["relation"])["id"]
        store.add_gift(household_id=household_id, note_id=note_id, giver_hint=e["giver_hint"],
                       type=e["type"], description=e["description"], amount=e["amount"])
        count += 1
    return count


if __name__ == "__main__":
    n = seed(reset="--reset" in sys.argv)
    print(f"Seeded {n} gifts into {config.DB_PATH}")
