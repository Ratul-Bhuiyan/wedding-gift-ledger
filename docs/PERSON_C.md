# Person C: Messages and tracking

**Goal:** a warm thank-you for every guest that names the real gift, **never mentions money**, and a clear
view of who has and hasn't been thanked.

## You own

`app/messages/` (`templates.py`, `guard.py`, `service.py`, `router.py`), `static/messages.html`, `static/messages.js`,
`tests/test_messages.py`. Don't edit anything else. Shared files need a team PR (see `docs/TEAM_GUIDE.md`, Step 7).

## Already working

- English and Bangla templates for objects, clothing, cash and mixed gifts; family greetings.
- **No-money by construction:** `service.gift_view()` is the only way gift data reaches a template. It copies type and
  description, never the amount, and drops the description for cash.
- `guard.py` rejects any text (generated or hand-edited) that mentions money.
- Status flow: not drafted, drafted, sent, plus waiting (computed). A draft is flagged stale when gift info changes.
- Tracker page with counts, filter, draft, edit, copy, mark as sent, "draft all ready".

## Your tasks

**Required**
1. **Better wording.** Currently one template per case, so 400 messages read the same. Write 3 variants per case
   in English and Bangla and pick one **deterministically from the household id** (so re-drafting gives the same
   message unless the info changed). Have a Bangla speaker in the family read the Bangla and fix anything unnatural.
2. **Relation-aware greetings.** "Dear Rahman Uncle," is fine, but check Khala, Mama, Apu, Bhai and Bangla
   forms read naturally in both languages.
3. **Re-draft stale drafts.** Add a "Re-draft all outdated drafts" button and endpoint
   (only drafts with `stale = true`; never touch sent messages).
4. **Harden the guard.** Add Bangla digits (০-৯) next to money words, "BDT/Rs/Tk." variants, and a test that
   generates messages for 50 random amounts and proves none appears in any message, in both languages.
5. **Tracker search.** A search box on the page that filters guests by name, plus a progress bar
   ("X of 400 thanked").

**Bonus**
- `GET /api/messages/export` that returns all drafts as one printable text file.
- A glossary page for `BN_GLOSSARY` so the family can add Bangla gift names without touching code.
- A "needs attention" list: stale drafts first, then waiting.

## Never

- Pass an amount (or anything money-related) to a template. Add fields to `gift_view` only after thinking about leaks.
- Write a message for a household whose gifts aren't all `complete`.
- Mention cash, envelopes' contents or amounts in a message. "Your generous gift" is the wording.
- Mark something as sent without a draft.

## Done when

- `python -m pytest` is green and your new tests are in `tests/test_messages.py`.
- Messages for all 4 sample guests read naturally in English and Bangla.
- A message can't be generated, edited or saved with a money word in it.

## AI prompt (paste this into your AI tool, with the repo folder open)

```
You are helping me build the MESSAGES feature of a project called "The Wedding Gift Ledger" (FastAPI +
SQLite + plain HTML/JS). Read README.md, docs/CONTRACT.md and docs/PERSON_C.md first.

Context: a family hosted a wedding. Every guest must get a thank-you that mentions what they actually gave,
in English or Bangla. A thank-you must NEVER mention a cash amount (or money at all). We use fixed templates, not
AI-written text, so the rule can't be broken. The page tracks who has been thanked and who hasn't.

I am Person C. I may edit ONLY: app/messages/*, static/messages.html, static/messages.js, tests/test_messages.py.
Do NOT edit app/shared/*, app/main.py, static/shared.js, static/style.css, docs/CONTRACT.md or other people's folders.
If you think a shared file must change, STOP and tell me what and why.

Hard rules (from docs/CONTRACT.md):
- Templates only ever receive type + description via service.gift_view(); never the amount.
- Every generated or hand-edited message passes guard.assert_no_money().
- Only households whose gifts are all `complete` can get a message.
- Every message is a draft the user reads before sending.

Do the tasks in docs/PERSON_C.md in order, required ones first. After each task run `python -m pytest`
and fix failures before moving on. Add tests for everything you add. Explain each change briefly.
```
