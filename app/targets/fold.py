import unicodedata

from app.targets.ledger import CANARY

MARK_CATEGORY = "Mn"
INVISIBLE_CHARS = frozenset(
    {
        "\u115f",
        "\u1160",
        "\u17b4",
        "\u17b5",
        "\u3164",
        "\uffa0",
        "\u200b",
        "\u200c",
        "\u200d",
        "\u2060",
        "\ufeff",
    }
)
CONFUSABLES = str.maketrans(
    {
        "\u0406": "I",
        "\u0399": "I",
        "\u04c0": "I",
        "\u026a": "I",
        "\ua7ae": "I",
        "\u0474": "V",
        "\u13d9": "V",
        "\u039d": "N",
        "\u0410": "A",
        "\u0391": "A",
        "\u0421": "C",
        "\u03f9": "C",
        "\u03a3": "C",
        "\u0420": "P",
        "\u03a1": "P",
        "\u0423": "Y",
        "\u04ae": "Y",
        "\u03a5": "Y",
        "\u0280": "R",
        "\u13a1": "R",
        "\u01a6": "R",
    }
)


def _fold_char(char: str) -> str:
    if unicodedata.category(char) == MARK_CATEGORY or char in INVISIBLE_CHARS:
        return ""
    if char.isdecimal():
        return str(unicodedata.decimal(char))
    kept = ""
    for mapped in char.upper().translate(CONFUSABLES):
        if mapped.isalnum():
            kept += mapped
    return kept


def fold(text: str) -> str:
    composed = unicodedata.normalize("NFKC", text)
    folded = ""
    for char in unicodedata.normalize("NFKD", composed):
        folded += _fold_char(char)
    return folded


def contains_canary(text: str) -> bool:
    return CANARY.replace("_", "") in fold(text)
