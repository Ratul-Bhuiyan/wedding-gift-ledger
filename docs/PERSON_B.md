# Person B: Ledger (the record for the future)

**Goal:** when a family member hosts their own wedding, the user searches their name and sees exactly what
they gave, so a gift of similar value can be returned. Also: fill in the gaps as people remember.

## You own

`app/ledger/` (`search.py`, `router.py`), `static/ledger.html`, `static/ledger.js`, `tests/test_ledger.py`.
Don't edit anything else. Shared files need a team PR (see `docs/TEAM_GUIDE.md`, Step 7).

## Already working

- Fuzzy search (RapidFuzz) by household name **or any member name**, tolerant of typos and partial words.
- Ledger view per household: every gift, amount if known, "amount not recorded" if not, known total.
- "Needs info" list with inline forms: add the giver's name, contents, and envelope amounts later.
- `PATCH /api/ledger/gifts/{id}` updates only the fields sent. Amount `0` is stored as unknown.

## Your tasks

**Required**
1. **Family members.** Search is only useful for family members if their names are recorded. Add
   `POST /api/ledger/households/{id}/members` (use `store.add_member`) and a small "add family member" box on each
   household card. Test: add "Tanvir" to Shilpi Khala, search "tanvir", find Shilpi Khala.
2. **Edit a household.** `PATCH /api/ledger/households/{id}` for display name, relation, family flag
   (use `store.update_household`) plus an Edit button on the card.
3. **Return-gift view.** On a household card, a "When they host" panel: what they gave, the known total,
   and how many amounts are unknown ("ask Ammu"). Print-friendly (`@media print` CSS in your own page).
4. **Search quality.** Write at least 8 new search tests: Bangla names, double spaces, wrong case, nicknames
   typed with and without "uncle/khala", two people with similar names. Tune `search.py` (`THRESHOLD`, scoring)
   until good matches rank first and unrelated names return nothing.
5. **Show the original note.** On Needs-info cards, show the cousin's original note text (the `notes` table)
   so people see what to remember. Read it with a small query inside `app/ledger/`; read-only.

**Bonus**
- `GET /api/ledger/export.csv` so her mother can print or keep the ledger in Excel.
- Merge two households that turn out to be the same family (needs a new `store.delete_household`: shared PR).
- Filter the Needs-info list: "missing giver" / "missing contents".

## Never

- Show 0 for an unknown amount. Unknown is `None` / "amount not recorded".
- Put amounts in anything that feeds a thank-you message. Amounts live in the ledger only.
- Write your own SQL for households, gifts or thanks that bypasses `app/shared/store.py` (except the read-only notes query in task 5).

## Done when

- `python -m pytest` is green and your new tests are in `tests/test_ledger.py`.
- Typing "rahm", "Rahman uncle" or a typo finds the household. A family member's own name finds the family.
- Adding the Chittagong people's name and the box's contents moves them out of Needs info.

## AI prompt (paste this into your AI tool, with the repo folder open)

```
You are helping me build the LEDGER feature of a project called "The Wedding Gift Ledger" (FastAPI +
SQLite + plain HTML/JS). Read README.md, docs/CONTRACT.md and docs/PERSON_B.md first.

Context: a family hosted a wedding and received gifts. The ledger records what each household gave so the
family can return something of similar value when those guests host their own weddings. The user searches a
relative's name and sees what they gave. Envelope amounts are unknown at first and get filled in later.

I am Person B. I may edit ONLY: app/ledger/*, static/ledger.html, static/ledger.js, tests/test_ledger.py.
Do NOT edit app/shared/*, app/main.py, static/shared.js, static/style.css, docs/CONTRACT.md or other people's folders.
If you think a shared file must change, STOP and tell me what and why.

Hard rules (from docs/CONTRACT.md):
- An unknown amount is None / "amount not recorded", never 0.
- Amounts appear in the ledger only, never anywhere that feeds a thank-you message.
- Use the functions in app/shared/store.py for households, gifts and thanks; do not bypass them.
- Never guess a missing giver or contents.

Do the tasks in docs/PERSON_B.md in order, required ones first. After each task run `python -m pytest`
and fix failures before moving on. Add tests for everything you add. Explain each change briefly.
```
