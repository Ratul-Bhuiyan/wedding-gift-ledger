"""Thank-you templates in English and Bangla. (Person C)

Templates, not AI: the wording is fixed and predictable, and it is impossible for the text to
invent a gift or mention cash. render() receives gift VIEWS (type + description only). There is
no amount anywhere in its inputs.
"""
import re

from app.shared import config

BN_DIGITS = str.maketrans("0123456789", "০১২৩৪৫৬৭৮৯")

# Small glossary so common gifts read naturally in Bangla. Unknown words fall back to the
# original text. Add more words here.
BN_GLOSSARY = {
    "dinner set": "ডিনার সেট", "tea set": "চায়ের সেট", "saree": "শাড়ি", "sari": "শাড়ি",
    "panjabi": "পাঞ্জাবি", "punjabi": "পাঞ্জাবি", "vase": "ফুলদানি", "blender": "ব্লেন্ডার",
    "rice cooker": "রাইস কুকার", "pressure cooker": "প্রেসার কুকার", "clock": "ঘড়ি",
    "watch": "ঘড়ি", "bedsheet": "বেডশিট", "towel": "তোয়ালে", "lamp": "ল্যাম্প",
    "showpiece": "শোপিস", "blanket": "কম্বল", "curtain": "পর্দা", "necklace": "গলার হার",
}


def bn_number(n: str) -> str:
    return n.translate(BN_DIGITS)


def bn_gift(description: str) -> str:
    """'2 sarees' -> '২টি শাড়ি', 'dinner set' -> 'ডিনার সেট'. Unknown text is kept as written."""
    text = description.strip().lower()
    count = None
    m = re.match(r"^(\d+)\s+(.+)$", text)
    if m:
        count, text = m.group(1), m.group(2)
    for candidate in (text, text.removesuffix("s"), text.removesuffix("es")):
        if candidate in BN_GLOSSARY:
            word = BN_GLOSSARY[candidate]
            return f"{bn_number(count)}টি {word}" if count else word
    return description.strip()


def _join_en(items: list) -> str:
    if len(items) <= 1:
        return "".join(items)
    return ", ".join(items[:-1]) + " and " + items[-1]


def _join_bn(items: list) -> str:
    if len(items) <= 1:
        return "".join(items)
    return ", ".join(items[:-1]) + " ও " + items[-1]


def render_en(name: str, is_family: bool, gifts: list) -> str:
    things = [f"the {g['description'].strip().lower()}" for g in gifts
              if g["type"] != "cash" and g.get("description")]
    has_cash = any(g["type"] == "cash" for g in gifts)
    if has_cash:
        things.append("your generous gift")
    if not things:
        things = ["your lovely gift"]
    greeting = f"Dear {name} and family," if is_family else f"Dear {name},"
    who = "you and your family" if is_family else "you"
    if has_cash and not any(g["type"] != "cash" for g in gifts):
        body = (f"Thank you so much for your generous gift and your heartfelt blessings on our "
                f"special day. Your kindness means more to us than we can say.")
    else:
        body = (f"Thank you so much for {_join_en(things)} you gave us at {config.WEDDING_NAME}. "
                f"It was such a thoughtful present, and we will treasure it and think of you.")
    return (f"{greeting}\n\n{body}\n\n"
            f"Having {who} with us made the day complete. We are truly grateful.\n\n"
            f"With love,\n{config.FAMILY_EN}")


def render_bn(name: str, is_family: bool, gifts: list) -> str:
    things = [bn_gift(g["description"]) for g in gifts
              if g["type"] != "cash" and g.get("description")]
    has_cash = any(g["type"] == "cash" for g in gifts)
    greeting = f"প্রিয় {name} ও পরিবার," if is_family else f"প্রিয় {name},"
    who = "আপনাকে ও আপনার পরিবারকে" if is_family else "আপনাকে"
    if has_cash and not things:
        body = ("আমাদের বিশেষ দিনে আপনার উদার উপহার ও আন্তরিক দোয়ার জন্য অশেষ ধন্যবাদ। "
                "আপনার ভালোবাসা আমাদের কাছে অনেক মূল্যবান।")
    else:
        if has_cash:
            things.append("আপনার উদার উপহার")
        if not things:
            things = ["আপনার সুন্দর উপহার"]
        body = (f"আমাদের বিয়েতে আপনার দেওয়া {_join_bn(things)}-এর জন্য আন্তরিক ধন্যবাদ। "
                f"আপনার এই ভালোবাসার উপহার আমরা যত্নে রাখব এবং আপনাকে মনে রাখব।")
    return (f"{greeting}\n\n{body}\n\n{who} পাশে পেয়ে আমাদের দিনটি পূর্ণ হয়েছে। "
            f"আমরা সত্যিই কৃতজ্ঞ।\n\nভালোবাসাসহ,\n{config.FAMILY_BN}")


def render(language: str, name: str, is_family: bool, gifts: list) -> str:
    if language == "bn":
        return render_bn(name, is_family, gifts)
    return render_en(name, is_family, gifts)
