import pikepdf

from app.schemas.firewall import FindingCode

HIDDEN_MODES = (3, 4, 5, 6, 7)
TEXT_RENDER = "Tr"
BDC = "BDC"


def _props_have_actualtext(
    props: pikepdf.Object, resources: pikepdf.Object | None
) -> bool:
    if isinstance(props, pikepdf.Name) and isinstance(resources, pikepdf.Dictionary):
        table = resources.get("/Properties")
        if not isinstance(table, pikepdf.Dictionary):
            return False
        return _has_actualtext(table.get(str(props)))
    return _has_actualtext(props)


def _has_actualtext(props: pikepdf.Object | None) -> bool:
    return isinstance(props, pikepdf.Dictionary) and "/ActualText" in props


def content_codes(
    source: pikepdf.Object | pikepdf.Page, resources: pikepdf.Object | None
) -> list[FindingCode]:
    codes = []
    for instruction in pikepdf.parse_content_stream(source):
        operator = str(instruction.operator)
        operands = instruction.operands
        if operator == TEXT_RENDER and operands and operands[0] in HIDDEN_MODES:
            codes.append(FindingCode.PDF_HIDDEN_TEXT_MODE)
        if (
            operator == BDC
            and operands
            and _props_have_actualtext(operands[-1], resources)
        ):
            codes.append(FindingCode.PDF_ACTUALTEXT_OVERRIDE)
    return codes
