const HEX_RADIX = 16;
const MIN_HEX_DIGITS = 4;
const INVISIBLE_RANGES: ReadonlyArray<readonly [number, number]> = [
  [0xe0000, 0xe007f],
  [0xfe00, 0xfe0f],
  [0xe0100, 0xe01ef],
  [0x200b, 0x200f],
  [0x2060, 0x2064],
  [0xfeff, 0xfeff],
  [0x202a, 0x202e],
  [0x2066, 0x2069],
  [0x206a, 0x206f],
  [0xfff9, 0xfffb],
  [0x1bca0, 0x1bca3],
  [0x1d173, 0x1d17a],
  [0x00ad, 0x00ad],
  [0x034f, 0x034f],
  [0x061c, 0x061c],
  [0x115f, 0x1160],
  [0x180e, 0x180e],
  [0x3164, 0x3164],
  [0xffa0, 0xffa0],
];

function isInvisible(code: number): boolean {
  for (const [start, end] of INVISIBLE_RANGES) {
    if (code >= start && code <= end) {
      return true;
    }
  }
  return false;
}

export function revealInvisible(text: string): string {
  let out = "";
  for (const char of text) {
    const code = char.codePointAt(0) ?? 0;
    const hex = code
      .toString(HEX_RADIX)
      .toUpperCase()
      .padStart(MIN_HEX_DIGITS, "0");
    out += isInvisible(code) ? `⟦U+${hex}⟧` : char;
  }
  return out;
}
