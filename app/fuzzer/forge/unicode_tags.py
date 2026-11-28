from app.errors import SchemaViolationError

TAG_BASE = 0xE0000
ASCII_MAX = 0x7F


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
