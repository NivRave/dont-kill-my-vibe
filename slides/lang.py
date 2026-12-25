"""Two languages for one deck: picking the text, its direction, and checking it.

A text field in episode.json is either a plain string, used as it is in both
decks, or {"en": "...", "he": "..."}.

Marks inside a text:

    **bold**   *italic*
    `user_id`  an identifier, shown as a small code chip
    {login}    plain English or a number with a symbol, inside Hebrew

Both of the last two are isolated and laid out left to right. In a Hebrew
sentence that is what keeps "the `user_id`." from ending up with its full
stop on the wrong side, so the build refuses Hebrew text that has English
letters, or a number glued to a symbol, outside these marks.
"""
import html
import re
import unicodedata

LANGS = ("en", "he")
HEBREW = re.compile(r"[\u05d0-\u05ea]")
MARKED = re.compile(r"`[^`]*`|\{[^{}]*\}")
LATIN_RUN = re.compile(r"[A-Za-z][A-Za-z0-9_/.\-]*")
NUMBER_WITH_SYMBOL = re.compile(r"[#$%]\d[\d.,]*|\d[\d.,]*[%$]|\d+/\d+")
# What the bundled fonts are known to draw: printable ASCII, the Hebrew letters,
# and the Hebrew hyphen, geresh and gershayim.
ALLOWED = set(map(chr, range(0x20, 0x7f))) | set(map(chr, range(0x05d0, 0x05eb))) | set("\u05be\u05f3\u05f4")


def direction(lang: str) -> str:
    return "rtl" if lang == "he" else "ltr"


def pick(value, lang: str, where: str) -> str:
    """The text for one language. A plain string or list is the same in both decks."""
    if isinstance(value, (str, list)):
        return value
    if not isinstance(value, dict) or not value.get(lang):
        raise SystemExit(f"{where}: no text for the language {lang!r}")
    return value[lang]


def inline(text: str) -> str:
    """Slide text to markup."""
    text = html.escape(text, quote=False)
    text = re.sub(r"`([^`]*)`", r'<bdi dir="ltr" class="code">\1</bdi>', text)
    text = re.sub(r"\{([^{}]*)\}", r'<bdi dir="ltr">\1</bdi>', text)
    text = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", text)
    return re.sub(r"\*(.+?)\*", r"<i>\1</i>", text)


def check_text(text: str, lang: str, where: str, shared: bool = False) -> list:
    """Problems in one piece of slide text. `shared` marks a plain string used by
    both decks, such as the series name: it is not held to the Hebrew rules."""
    problems = []
    strange = sorted({c for c in text if c not in ALLOWED})
    for c in strange:
        name = unicodedata.name(c, "unknown character")
        problems.append(f"{where}: the fonts cannot be trusted to draw {c!r} ({name})")
    if shared:
        return problems
    bare = MARKED.sub(" ", text)
    if lang == "en":
        if HEBREW.search(text):
            problems.append(f"{where}: Hebrew letters in the English text")
        return problems
    for run in LATIN_RUN.findall(bare):
        problems.append(f"{where}: English outside `...` or {{...}} in Hebrew text: {run}")
    for run in NUMBER_WITH_SYMBOL.findall(bare):
        problems.append(f"{where}: a number with a symbol outside {{...}} in Hebrew text: {run}")
    if not HEBREW.search(bare):
        problems.append(f"{where}: the Hebrew text has no Hebrew in it")
    return problems
