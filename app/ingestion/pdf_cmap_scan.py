import re

CMAP_BLOCK = re.compile(rb"begin(bfchar|bfrange)(.*?)end\1", re.DOTALL)
TOKEN = re.compile(rb"<([0-9A-Fa-f\s]*)>|(\[)|(\])")
MAX_DEST_CHARS = 2
BFCHAR = b"bfchar"
OPEN = b"["
RANGE_BOUNDS = 2
CHAR_SOURCE = 1
PAD_DIGIT = b"0"


def _tokens(body: bytes) -> list[tuple[bytes, bytes, bytes]]:
    return list(TOKEN.findall(body))


def _long(hex_text: bytes) -> bool:
    digits = b"".join(hex_text.split())
    if len(digits) % 2:
        digits += PAD_DIGIT
    decoded = bytes.fromhex(digits.decode()).decode("utf-16-be", "replace")
    return len(decoded) > MAX_DEST_CHARS


def _bfchar_dests(tokens: list[tuple[bytes, bytes, bytes]]) -> list[bytes]:
    dests = []
    for token in tokens[CHAR_SOURCE::2]:
        dests.append(token[0])
    return dests


def _bfrange_dests(tokens: list[tuple[bytes, bytes, bytes]]) -> list[bytes]:
    dests: list[bytes] = []
    index = 0
    while index < len(tokens):
        index += RANGE_BOUNDS
        if index < len(tokens) and tokens[index][1] == OPEN:
            index += 1
            while index < len(tokens) and not tokens[index][2]:
                dests.append(tokens[index][0])
                index += 1
        elif index < len(tokens):
            dests.append(tokens[index][0])
        index += 1
    return dests


def cmap_anomaly(data: bytes) -> bool:
    for block in CMAP_BLOCK.finditer(data):
        tokens = _tokens(block.group(2))
        dests = (
            _bfchar_dests(tokens)
            if block.group(1) == BFCHAR
            else _bfrange_dests(tokens)
        )
        for dest in dests:
            if _long(dest):
                return True
    return False
