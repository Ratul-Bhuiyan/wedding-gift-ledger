"""Last line of defence: no thank-you text may mention money. (Person C)

The generator never receives the amount field, so a leak should be impossible. This guard
also catches human mistakes, e.g. someone typing "5000 tk" into a draft or a description.
"""
import re

MONEY = re.compile(
    r"(৳|\$|£|€|\bbdt\b|\btk\b|\btaka\b|\busd\b|\brs\.?(?=\W|$)|\bmoney\b|\bcash\b|\bamount\b|"
    r"টাকা|নগদ|\d[\d,]*\s*/-)",
    re.IGNORECASE,
)


class MoneyMentioned(ValueError):
    """Raised when text that is about to go in a thank-you mentions cash or an amount."""


def assert_no_money(text: str) -> None:
    m = MONEY.search(text or "")
    if m:
        raise MoneyMentioned(
            f"The message mentions money ('{m.group(0)}'). Thank-you messages must never "
            "mention cash or amounts. Edit the text and try again.")
