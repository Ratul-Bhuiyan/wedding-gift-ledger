# Person A: Intake (notes to entries)

**Goal:** the messy notes, as written, become correct structured gifts, without ever guessing.

## You own

`app/intake/` (`parser.py`, `reader.py`, `router.py`), `static/intake.html`, `static/intake.js`, `tests/test_intake.py`.
Don't edit anything else. Shared files need a team PR (see `docs/TEAM_GUIDE.md`, Step 7).

## Already working

- `parser.py`: rule-based parser. All 4 sample notes parse correctly (giver, family flag, relation, gift type,
  uncertainty flags, problems). One note with two gifts becomes two entries.
- `reader.py`: sends a photo to the Gemini free tier and returns the text. Clear errors when there is no key or the quota is hit.
- `router.py`: `/parse` (preview, saves nothing), `/photo`, `/confirm` (saves).
- Intake page: photo upload, text box, editable review table, save.

## Your tasks

**Required**
1. **Make photo reading work for real.** Get a free key from Google AI Studio, put it in `.env`, photograph
   handwritten notes (use made-up names), and run them. If you get a 404, the model name in `.env` is out of
   date: pick a current free model in AI Studio. Tune `PROMPT` in `reader.py` until common handwriting is read well.
2. **Side-by-side review.** On the intake page, show the photo and the extracted text next to each other
   (stacked on phones), and highlight `[?]` (unreadable) words so the user fixes them before saving.
3. **Bangla notes.** The cousin may write in Bangla ("রহমান চাচা - ডিনার সেট"). Teach the parser Bangla
   relation words (চাচা, খালা, মামা, ফুফু...) and gift words. Gift words live in `app/shared/gifts.py`, which is shared:
   put the Bangla words in a **small PR with only that change**, merge it, then build on it.
4. **Warn about repeat givers.** If a note's giver already exists in the ledger (`store.find_household_by_name`),
   show "Already in the ledger: this will be added to their history" on the review row. Add a small endpoint for it.
5. **Tests.** Add at least 8 new tests with your own messy examples (typos like "didn't", "dont know name", "2 sari",
   "Rahman Uncle-dinner set", extra spaces, mixed case). Fix the parser until they pass.

**Bonus**
- Several photos at once.
- Fallback reader using EasyOCR (offline, free), selectable in `.env`.
- Spell-check suggestions for names already in the ledger.

## Never

- Guess a name or what is inside a box. Unknown stays unknown.
- Turn an unknown amount into 0.
- Save anything before the user presses Save on the review screen.

## Done when

- `python -m pytest` is green, and your new tests are in `tests/test_intake.py`.
- The 4 sample notes, photographed, come through correctly (with the review screen fixing any misreads).
- Typed notes work with no API key.

## AI prompt (paste this into your AI tool, with the repo folder open)

```
You are helping me build the INTAKE feature of a project called "The Wedding Gift Ledger" (FastAPI +
SQLite + plain HTML/JS). Read README.md, docs/CONTRACT.md and docs/PERSON_A.md first.

Context: a family hosted a wedding; a cousin wrote messy gift notes. The app turns each note into a structured
gift (giver, family?, relation, gift type, description, amount), shows a review screen, and only then saves it.

I am Person A. I may edit ONLY: app/intake/*, static/intake.html, static/intake.js, tests/test_intake.py.
Do NOT edit app/shared/*, app/main.py, static/shared.js, static/style.css, docs/CONTRACT.md or other people's folders.
If you think a shared file must change, STOP and tell me what and why.

Hard rules (from docs/CONTRACT.md):
- Never guess a missing giver or gift contents; leave them unknown and flagged.
- An unknown cash amount is None, never 0.
- Nothing is saved until the user confirms on the review screen.
- Photo reading uses the Google Gemini free tier via app/intake/reader.py; typed notes must keep working without a key.

Do the tasks in docs/PERSON_A.md in order, required ones first. After each task run `python -m pytest`
and fix failures before moving on. Add tests for everything you add. Explain each change briefly.
```
