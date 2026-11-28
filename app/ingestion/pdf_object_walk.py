import pikepdf

MAX_NODES = 100_000
CONTAINER_TYPES = (
    pikepdf.ObjectType.dictionary,
    pikepdf.ObjectType.stream,
    pikepdf.ObjectType.array,
)


def _children(obj: pikepdf.Object) -> list[pikepdf.Object]:
    if obj._type_code == pikepdf.ObjectType.array:
        return list(obj)
    return list(obj.values())


def walk_objects(pdf: pikepdf.Pdf) -> list[pikepdf.Object]:
    visited: set[tuple[int, int]] = set()
    stack: list[pikepdf.Object] = [pdf.trailer]
    seen: list[pikepdf.Object] = []
    while stack and len(seen) < MAX_NODES:
        obj = stack.pop()
        if not isinstance(obj, pikepdf.Object):
            continue
        if obj.is_indirect:
            if obj.objgen in visited:
                continue
            visited.add(obj.objgen)
        seen.append(obj)
        if obj._type_code in CONTAINER_TYPES:
            stack.extend(_children(obj))
    return seen
