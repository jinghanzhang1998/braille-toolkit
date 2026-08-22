"""Conversion helpers for Braille ASCII, Unicode Braille, and dot notation."""

from __future__ import annotations

from typing import Literal


BrailleFormat = Literal["ascii", "unicode", "dots"]
BrailleGrade = Literal["grade1", "grade2"]

FORMATS: tuple[BrailleFormat, ...] = ("ascii", "unicode", "dots")
GRADES: tuple[BrailleGrade, ...] = ("grade1", "grade2")

# Canonical North American Braille ASCII (BRF) map used by the benchmark.
UNICODE_TO_BRF = {
    0x2800: " ", 0x2801: "a", 0x2802: "1", 0x2803: "b", 0x2804: "'",
    0x2805: "k", 0x2806: "2", 0x2807: "l", 0x2808: "`", 0x2809: "c",
    0x280A: "i", 0x280B: "f", 0x280C: "/", 0x280D: "m", 0x280E: "s",
    0x280F: "p", 0x2810: '"', 0x2811: "e", 0x2812: "3", 0x2813: "h",
    0x2814: "9", 0x2815: "o", 0x2816: "6", 0x2817: "r", 0x2818: "~",
    0x2819: "d", 0x281A: "j", 0x281B: "g", 0x281C: ">", 0x281D: "n",
    0x281E: "t", 0x281F: "q", 0x2820: ",", 0x2821: "*", 0x2822: "5",
    0x2823: "<", 0x2824: "-", 0x2825: "u", 0x2826: "8", 0x2827: "v",
    0x2828: ".", 0x2829: "%", 0x282A: "{", 0x282B: "$", 0x282C: "+",
    0x282D: "x", 0x282E: "!", 0x282F: "&", 0x2830: ";", 0x2831: ":",
    0x2832: "4", 0x2833: "|", 0x2834: "0", 0x2835: "z", 0x2836: "7",
    0x2837: "(", 0x2838: "_", 0x2839: "?", 0x283A: "w", 0x283B: "}",
    0x283C: "#", 0x283D: "y", 0x283E: ")", 0x283F: "=", 0x2873: "\\",
}
BRF_TO_UNICODE = {value: chr(codepoint) for codepoint, value in UNICODE_TO_BRF.items()}


def normalize_grade(grade: str) -> BrailleGrade:
    aliases = {"g1": "grade1", "1": "grade1", "g2": "grade2", "2": "grade2"}
    normalized = aliases.get(grade.lower(), grade.lower())
    if normalized not in GRADES:
        raise ValueError(f"Unsupported Braille grade: {grade!r}")
    return normalized  # type: ignore[return-value]


def normalize_format(output_format: str) -> BrailleFormat:
    normalized = output_format.lower()
    if normalized not in FORMATS:
        raise ValueError(f"Unsupported Braille format: {output_format!r}")
    return normalized  # type: ignore[return-value]


def unicode_to_ascii(text: str) -> str:
    """Map Unicode Braille cells to BRF characters, preserving other text."""
    return "".join(UNICODE_TO_BRF.get(ord(char), char) for char in text)


def ascii_to_unicode(text: str) -> str:
    """Map BRF characters to Unicode Braille cells, preserving unknown text."""
    return "".join(BRF_TO_UNICODE.get(char, char) for char in text)


def unicode_to_dots(text: str) -> str:
    """Encode Unicode Braille as space-separated dot-number cells.

    The token ``0`` represents the blank Braille cell.
    """
    cells: list[str] = []
    for char in text:
        codepoint = ord(char)
        if not 0x2800 <= codepoint <= 0x28FF:
            cells.append(char)
            continue
        bits = codepoint - 0x2800
        cells.append(
            "0" if bits == 0 else "-".join(
                str(dot + 1) for dot in range(8) if bits & (1 << dot)
            )
        )
    return " ".join(cells)


def dots_to_unicode(text: str) -> str:
    """Decode space-separated dot-number cells into Unicode Braille."""
    output: list[str] = []
    for token in text.split():
        if token == "0":
            output.append(chr(0x2800))
            continue
        dots = token.split("-")
        if not dots or any(not dot.isdigit() or not 1 <= int(dot) <= 8 for dot in dots):
            output.append(token)
            continue
        bits = 0
        for dot in dots:
            bits |= 1 << (int(dot) - 1)
        output.append(chr(0x2800 + bits))
    return "".join(output)


def dots_to_ascii(text: str) -> str:
    return unicode_to_ascii(dots_to_unicode(text))


def normalize_to_ascii(text: str, input_format: str) -> str:
    """Normalize any supported representation to BRF for comparison."""
    fmt = normalize_format(input_format)
    if fmt == "ascii":
        return text
    if fmt == "unicode":
        return unicode_to_ascii(text)
    return dots_to_ascii(text)
