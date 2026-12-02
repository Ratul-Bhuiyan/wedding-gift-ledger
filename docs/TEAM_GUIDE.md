# Team guide: step by step

The project already runs. Each of you owns **one feature folder**, improves it with your AI, and
merges it through GitHub. Because nobody edits another person's files, merges stay clean.

| | Person A: Intake | Person B: Ledger | Person C: Messages |
|---|---|---|---|
| Backend | `app/intake/` | `app/ledger/` | `app/messages/` |
| Page | `static/intake.html`, `intake.js` | `static/ledger.html`, `ledger.js` | `static/messages.html`, `messages.js` |
| Tests | `tests/test_intake.py` | `tests/test_ledger.py` | `tests/test_messages.py` |
| Brief | `docs/PERSON_A.md` | `docs/PERSON_B.md` | `docs/PERSON_C.md` |

**Shared files (nobody edits alone):** `app/shared/*`, `app/main.py`, `static/shared.js`,
`static/style.css`, `docs/CONTRACT.md`, `tests/conftest.py`, `tests/test_integration.py`.

---

## Step 1: One person sets up the repository (about 10 minutes)

Every zip contains the same git history (one starting commit called "Skeleton"). That is what lets your
branches merge later. **Never run `git init` again.**

Pick a lead (Person A). On github.com they create an **empty private repository** (no README), then in their folder:

```bash
git remote add origin https://github.com/<you>/<repo>.git
git push -u origin main
```

Persons B and C wait until the lead says `main` is pushed.

On GitHub:
1. **Settings, Collaborators:** add the other two.
2. **Settings, Branches, Add rule** for `main`: require a pull request before merging, require 1 approval.
3. Open `.github/CODEOWNERS` and replace the three placeholder usernames (small commit on `main`, before others start).

## Step 2: Everyone gets it running (about 10 minutes)

```bash
cd wedding-gift-ledger             # unzipped from your zip; it is already a git repo
git remote add origin https://github.com/<you>/<repo>.git   # B and C: after the lead pushed main
git fetch origin
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python -m pytest                   # everything should pass
python -m app.seed --reset
uvicorn app.main:app --reload      # open http://127.0.0.1:8000
```

Click through all three screens so you know what the whole product does.

## Step 3: Make your branch

```bash
git checkout -b feature/intake      # A
git checkout -b feature/ledger      # B
git checkout -b feature/messages    # C
```

## Step 4: Build with your AI

1. Open your brief: `docs/PERSON_A.md`, `PERSON_B.md` or `PERSON_C.md`.
2. Paste the **AI prompt** from the bottom of the brief into your AI tool (open the repo folder in it).
3. Work through the numbered tasks. Required ones first, bonus ones only if time allows.
4. After every task: `python -m pytest`. Don't move on while something is red.
5. Check by hand: run the server and use your screen.

Rules for the AI (they are in the prompt, but you must enforce them):
- Edit only your own files. If it wants to change a shared file, stop and tell the team.
- Don't change the data rules in `docs/CONTRACT.md`.
- Add tests for everything you add.

## Step 5: Commit small, push often

```bash
git add app/intake static/intake.html static/intake.js tests/test_intake.py   # your own files only
git status                           # nothing from other people's folders?
git commit -m "intake: read Bangla notes"
git pull --rebase origin main        # bring in whatever others merged
python -m pytest
git push -u origin feature/intake
```

## Step 6: Pull request and review

1. On GitHub: **Compare & pull request** into `main`.
2. Write what you changed and which tests prove it.
3. **Another teammate reviews it:** pull the branch, run `pytest`, try the screen, approve.
4. Merge with **Squash and merge**.
5. Everyone else: `git pull --rebase origin main` straight away.

Suggested order: **B (ledger), then C (messages), then A (intake).** Any order works because
nobody shares files. Merge each person as soon as their required tasks are done, not all at the end.

## Step 7: If you need a shared file changed

Examples: a new database column, a new store function, a new gift word in `app/shared/gifts.py`.

1. Tell the team in the group chat first.
2. One person makes a PR containing **only** the shared change (plus `docs/CONTRACT.md` if the contract changed).
3. All three approve and merge. Everyone pulls. Then build on it.

## Step 8: Merge conflicts (rare)

A conflict means two people edited the same file. Don't panic and don't force-push.

```bash
git pull --rebase origin main
# open the conflicted file, keep both sides' real changes, delete the <<<<<<< ======= >>>>>>> lines
git add <file>
git rebase --continue
python -m pytest
```

Stuck? Ask the file's owner to resolve it with you.

## Step 9: Final integration (all three together)

On a fresh clone of `main`:

```bash
python -m pytest                      # all green, including tests/test_integration.py
python -m app.seed --reset
uvicorn app.main:app --reload
```

Then walk through this checklist **on screen** (it is also what `test_integration.py` checks):

- [ ] "Rahman uncle - dinner set": the message names the dinner set. Searching `rahman` finds him.
- [ ] "Shilpi khala + family, envelope": a message to the whole family that mentions no amount and no money word.
- [ ] "the people from Chittagong - 2 sarees": no message until a name is added, then the message mentions "2 sarees".
- [ ] "big box, no card???": blocked until the giver **and** the contents are added.
- [ ] Enter an envelope amount: it shows in the ledger, never in the message. Unknown amounts show "amount not recorded", never 0.
- [ ] Add info after a draft exists: the draft is flagged "info changed: re-draft".
- [ ] The tracker shows how many of the guests are not yet thanked.
- [ ] Try with the photo upload (with a Gemini key) and also without one (typed notes).

## Notes for the report

- **Privacy:** on the Gemini free tier Google may use submitted photos to improve its products.
  Use made-up names for the public demo, and say so in the report.
- **Quota:** the free tier has rate limits and model names change, so the typed-notes path is the safety net.
- **Design choices worth explaining:** templates instead of AI-written messages (the no-money rule can't
  be broken by a model), NULL instead of 0 for unknown amounts, human review before anything is saved or sent.
