"""Fail-closed liblouis wrapper with synchronized output representations."""

from __future__ import annotations

import importlib
import re
from typing import Any

from .errors import LiblouisUnavailableError, TranslationError
from .formats import (
    FORMATS,
    BrailleFormat,
    normalize_format,
    normalize_grade,
    normalize_to_ascii,
    unicode_to_dots,
)


TABLES = {
    "grade1": "en-ueb-g1.ctb",
    "grade2": "en-ueb-g2.ctb",
}


def strip_presentation_escapes(text: str) -> str:
    """Remove only unambiguous LaTeX escapes around BRF answer cells."""
    text = re.sub(r"\\([#$%&_])", r"\1", text)
    return re.sub(r"\$(?=#)", "", text)


class Translator:
    """Translate English UEB through liblouis.

    The native dependency is loaded lazily so preprocessing and schema tools can
    still be imported in environments that have not installed liblouis yet.
    """

    def __init__(self, louis_module: Any | None = None):
        self._louis = louis_module

    @property
    def louis(self) -> Any:
        if self._louis is None:
            try:
                self._louis = importlib.import_module("louis")
            except ImportError as exc:
                raise LiblouisUnavailableError(
                    "Install liblouis with its Python bindings and make the UEB tables "
                    "discoverable. See the Braille Toolkit installation guide."
                ) from exc
        return self._louis

    def table(self, grade: str) -> str:
        return TABLES[normalize_grade(grade)]

    def translate(
        self,
        text: str,
        grade: str = "grade1",
        output_format: str = "ascii",
    ) -> str:
        grade = normalize_grade(grade)
        fmt: BrailleFormat = normalize_format(output_format)
        table = self.table(grade)
        try:
            if fmt == "ascii":
                return self.louis.translateString([table], text)
            unicode_text, *_ = self.louis.translate(
                [table], text, mode=self.louis.dotsIO | self.louis.ucBrl
            )
            if fmt == "unicode":
                return unicode_text
            return unicode_to_dots(unicode_text)
        except Exception as exc:
            raise TranslationError(
                f"liblouis translation failed for {grade}/{fmt}: {exc}"
            ) from exc

    def translate_all(self, text: str, grade: str = "grade1") -> dict[str, str]:
        """Generate all public representations for one grade."""
        return {fmt: self.translate(text, grade, fmt) for fmt in FORMATS}

    def back_translate(
        self,
        braille_text: str,
        grade: str = "grade1",
        input_format: str = "ascii",
    ) -> str:
        grade = normalize_grade(grade)
        ascii_text = strip_presentation_escapes(
            normalize_to_ascii(braille_text, input_format)
        )
        try:
            return self.louis.backTranslateString([self.table(grade)], ascii_text)
        except Exception as exc:
            raise TranslationError(
                f"liblouis back-translation failed for {grade}: {exc}"
            ) from exc

    def round_trip(self, text: str, grade: str = "grade1") -> str:
        return self.back_translate(self.translate(text, grade, "ascii"), grade, "ascii")

    def self_test(self) -> None:
        """Fail loudly when bindings or UEB tables are misconfigured."""
        expected = ",hello1 world4"
        actual = self.translate("Hello, world.", "grade1", "ascii")
        if actual != expected:
            raise TranslationError(
                f"Grade 1 self-test failed: got {actual!r}, expected {expected!r}. "
                "Check LOUIS_TABLEPATH and the installed UEB tables."
            )
        source = "the answer is forty two"
        for grade in ("grade1", "grade2"):
            restored = self.round_trip(source, grade)
            if source not in restored.lower():
                raise TranslationError(
                    f"{grade} round-trip self-test failed: {source!r} -> {restored!r}"
                )

    def version(self) -> str:
        version = getattr(self.louis, "version", None)
        return str(version() if callable(version) else "unknown")
