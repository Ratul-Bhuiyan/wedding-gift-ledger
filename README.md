# The Wedding Gift Ledger

Turns messy handwritten gift notes into (1) a thank-you message for every guest that names the
real gift and never mentions money, and (2) a private ledger of what each family gave, so the
family can give something of similar value when those guests host their own weddings.
(SE 331 live coding assessment.)

## What it does

| Screen | What you do |
|---|---|
| **1. Add notes** | Upload a photo of the notes (Google Gemini free tier reads it) or type them. Check the text next to the photo, fix mistakes, save. |
| **2. Ledger** | Search any relative by name and see what they gave. Fill in missing names, contents and envelope amounts later. |
| **3. Thank-yous** | Draft messages in English or Bangla, edit, copy, mark as sent. Tracks who is thanked and who is waiting. |

Rules the code enforces (and tests prove):

- Never guess. A note with no giver, or an unknown gift, waits in **Needs info** and gets no message.
- Cash amounts are **unknown (blank), never 0**, until someone enters them.
- A thank-you message **never contains money**. The generator is never given the amount.

## Run it

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env               # optional: add GEMINI_API_KEY for photo reading
python -m pytest                   # all tests should pass
python -m app.seed --reset         # loads the 4 sample notes
uvicorn app.main:app --reload
```

Open http://127.0.0.1:8000. API docs are at http://127.0.0.1:8000/docs.

Without a Gemini key everything works except photo upload: type or paste the notes instead.

## Layout

```
app/
  shared/     the contract: database, store.py, gift words, config   (change only via team PR)
  intake/     Person A: parser, Gemini photo reader, intake API
  ledger/     Person B: fuzzy search, ledger API, gap filling
  messages/   Person C: templates, no-money guard, thanks tracking
  main.py     wires the three routers (already done, nobody edits it)
static/       one page + script per feature, plus shared.js / style.css
tests/        one test file per person, plus the end-to-end test
docs/         CONTRACT.md, TEAM_GUIDE.md, PERSON_A.md, PERSON_B.md, PERSON_C.md
```

Start with `docs/TEAM_GUIDE.md`.
