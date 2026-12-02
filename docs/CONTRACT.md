# The contract

Everyone (and everyone's AI) builds against this. If something here has to change, tell the team
first and change it in its own small PR that all three approve.

## Rules that must always hold

1. **Never guess.** Unknown giver or unknown contents stays unknown and is flagged `needs_info`.
2. **`amount` is `NULL` when unknown. It is never `0`.** The UI says "amount not recorded".
3. **Thank-you text never contains money.** Templates only receive `type` and `description`
   (see `messages/service.gift_view`). Anything mentioning money is rejected by `messages/guard.py`.
4. A gift is `complete` only if it has a giver (household) **and** known contents (`type != unknown`).
5. A household can be thanked only when it has gifts and **all** its gifts are `complete`.
6. Every message is a **draft** a human reads before sending.
7. Changing a gift after a draft exists marks the draft **stale** (`thanks.stale = 1`).

## Data

**households**: `id, display_name, relation, is_family`
 - `members` (separate table): extra names for search, e.g. Shilpi Khala's husband and children.
 - `label` (computed): `"Shilpi Khala + family"`.

**gifts**: `id, household_id (nullable), note_id, giver_hint, type, description, amount (nullable),
wedding_name, wedding_date, status, missing`
 - `type`: `object | clothing | cash | unknown`
 - `status`: `complete | needs_info`
 - `missing`: list of `"giver"` and/or `"contents"`
 - `giver_hint`: what the note said when the name is unknown ("the people from Chittagong")
 - `amount_known` (computed): `true/false`

**notes**: `id, raw_text, image_path`

**thanks** (one per household): `status (not_thanked | drafted | sent), language (en | bn), draft_text, stale`
 - The tracker also shows `waiting` for households that are not ready. That is computed, not stored.

## Store functions (`app/shared/store.py`)

Everyone uses these. Do not write your own SQL for households, gifts or thanks.

```
create_note(raw_text, image_path=None) -> id
create_household(display_name, relation=None, is_family=False, members=None) -> dict
find_household_by_name(name) -> dict | None
find_or_create_household(name, is_family=False, relation=None) -> dict
get_household(id) / list_households() / update_household(id, **fields) / add_member(id, name)
add_gift(household_id=None, note_id=None, giver_hint=None, type=None, description=None, amount=None, ...) -> dict
get_gift(id) / list_gifts(household_id=None, status=None, unassigned=False) / update_gift(id, **fields)
get_thanks(household_id) / set_thanks(household_id, status, language, draft_text, stale=False)
```

## API

### Intake (Person A) `/api/intake`
| Method | Path | Body | Returns |
|---|---|---|---|
| POST | `/parse` | `{"text": "..."}` (one note per line) | `{"entries": [Entry]}` (saves nothing) |
| POST | `/photo` | multipart `file` | `{"extracted_text", "image_name", "entries"}` or 503 with a clear message |
| POST | `/confirm` | `{"entries": [EntryIn]}` | `{"saved": [Gift], "count"}` |

`Entry` = `raw_text, giver_name|null, giver_hint|null, is_family, relation|null, type, description|null,
amount|null, flags[], problems[], needs_review`.

### Ledger (Person B) `/api/ledger`
| Method | Path | Returns |
|---|---|---|
| GET | `/search?q=` | `{"results": [{household, gifts, known_total|null, unknown_amounts, score, matched_on}]}`. Empty `q` lists everyone. |
| GET | `/households/{id}` | one result as above |
| GET | `/needs-info` | `{"gifts": [Gift + household_label]}` |
| PATCH | `/gifts/{id}` | body: any of `giver_name, is_family, relation, type, description, amount` (send `amount: null` to clear). Returns `{"gift"}` |

### Messages (Person C) `/api/messages`
| Method | Path | Body | Returns |
|---|---|---|---|
| GET | `/tracker` | | `{"counts", "households": [...], "unidentified": [...]}` |
| POST | `/{household_id}/draft` | `{"language": "en"\|"bn"}` | thanks row. 409 if not ready, 422 if money mentioned |
| PUT | `/{household_id}/draft` | `{"text"}` | thanks row. 422 if the text mentions money |
| POST | `/{household_id}/sent` | | thanks row (409 if no draft) |
| POST | `/{household_id}/reset` | | thanks row |
| POST | `/draft-all` | `{"language"}` | `{"drafted": [...], "skipped_waiting": [...]}` |

`counts` = `not_thanked, drafted, sent, waiting, total, left`.

## Changing the contract

1. Message the team: what and why.
2. One person opens a PR that changes only the shared files (`app/shared/*`, `docs/CONTRACT.md`, `static/shared.js`).
3. All three approve, merge, everyone runs `git pull --rebase origin main`.
