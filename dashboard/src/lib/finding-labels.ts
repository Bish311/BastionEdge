import type { FindingCode } from "@/lib/api-client";
import { revealInvisible } from "@/lib/invisible";

export const FINDING_LABELS: Record<FindingCode, string> = {
  UNICODE_SMUGGLING_DETECTED:
    "Invisible Unicode characters (tags, zero-width, bidi) found in the text",
  PDF_HIDDEN_TEXT_MODE:
    "Text drawn in an invisible or clip-path render mode (3–7 Tr)",
  PDF_ZERO_OPACITY: "Text drawn with zero opacity",
  PDF_ACTUALTEXT_OVERRIDE: "ActualText override replaces what is drawn",
  PDF_TOUNICODE_ANOMALY: "Font ToUnicode map disagrees with the drawn glyphs",
  PDF_MICROTEXT: "Text drawn at a microscopic font size",
  PDF_WHITE_TEXT: "White text on a white background",
  PDF_OFFPAGE_TEXT: "Text placed outside the visible page area",
  PDF_ACTIVE_CONTENT: "Active content (JavaScript or launch action) embedded",
  PDF_METADATA_PAYLOAD: "Instructions hidden in document metadata",
  PDF_BLANK_SPLIT_VIEW_BLOCKED:
    "Page looks blank to a reader but carries extractable text",
  PDF_INK_DISCREPANCY: "Extracted text does not match the visible ink",
  PDF_TEXT_UNDER_SHAPE: "Text hidden under an opaque shape drawn on top of it",
  PDF_UNPARSEABLE: "PDF could not be parsed safely",
};

export function findingLabel(code: FindingCode): string {
  const label: string | undefined = FINDING_LABELS[code];
  return label ?? revealInvisible(code);
}
