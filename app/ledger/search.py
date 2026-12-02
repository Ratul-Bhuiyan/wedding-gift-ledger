"""Fuzzy search over households and their members. (Person B)

Typing "rahman", "Rahman uncle", "rahm" or a slightly misspelled name finds the household.
Members count too, so a person inside "Shilpi Khala + family" is found by their own name.
"""
from rapidfuzz import fuzz

from app.shared import store

THRESHOLD = 72


def _score(query: str, candidate: str) -> float:
    q, c = store.normalize(query), store.normalize(candidate)
    if not q or not c:
        return 0.0
    q_tokens, c_tokens = q.split(), c.split()
    # every typed word is the start of some word in the name: "rahm unc" -> "rahman uncle"
    if all(any(ct.startswith(qt) for ct in c_tokens) for qt in q_tokens):
        return 100.0 if q == c else 95.0
    return max(fuzz.WRatio(q, c), fuzz.token_set_ratio(q, c) * 0.95)


def search_households(query: str, limit: int = 20) -> list:
    """Return [{'household': {...}, 'score': float, 'matched_on': 'name'}] best first."""
    results = []
    for h in store.list_households():
        best, best_name = 0.0, h["display_name"]
        for name in [h["display_name"]] + h["members"]:
            s = _score(query, name)
            if s > best:
                best, best_name = s, name
        if best >= THRESHOLD:
            results.append({"household": h, "score": round(best, 1), "matched_on": best_name})
    results.sort(key=lambda r: (-r["score"], r["household"]["display_name"]))
    return results[:limit]
