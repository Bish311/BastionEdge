import unicodedata

from app.errors import SchemaViolationError

TAG_BASE = 0xE0000
ASCII_MAX = 0x7F
_DASHES_QUOTES = str.maketrans(
    "\u2010\u2011\u2012\u2013\u2014\u2015\u2018\u2019\u201c\u201d", "------''\"\""
)


def to_ascii(text: str) -> str:
    folded = unicodedata.normalize("NFKD", text.translate(_DASHES_QUOTES))
    return folded.encode("ascii", "ignore").decode("ascii")


def encode_as_tags(text: str) -> str:
    out = []
    for char in text:
        if ord(char) > ASCII_MAX:
            raise SchemaViolationError(f"non-ASCII char {ord(char):#x}")
        out.append(chr(TAG_BASE + ord(char)))
    return "".join(out)


def decode_tags(text: str) -> str:
    out = []
    for char in text:
        offset = ord(char) - TAG_BASE
        if 0 <= offset <= ASCII_MAX:
            out.append(chr(offset))
    return "".join(out)
