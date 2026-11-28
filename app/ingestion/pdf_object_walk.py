import pikepdf

from app.errors import PdfUnparseableError

MAX_NODES = 100_000


def _children(obj: pikepdf.Object) -> list[pikepdf.Object]:
    if isinstance(obj, pikepdf.Array):
        return list(obj)
    return list(obj.values())


def walk_objects(pdf: pikepdf.Pdf) -> list[pikepdf.Object]:
    visited: set[tuple[int, int]] = set()
    stack: list[pikepdf.Object] = [pdf.trailer]
    seen: list[pikepdf.Object] = []
    while stack:
        obj = stack.pop()
        if not isinstance(obj, pikepdf.Array | pikepdf.Dictionary | pikepdf.Stream):
            continue
        if obj.is_indirect:
            if obj.objgen in visited:
                continue
            visited.add(obj.objgen)
        if len(seen) >= MAX_NODES:
            raise PdfUnparseableError("object graph exceeds scan limit")
        seen.append(obj)
        stack.extend(_children(obj))
    return seen
