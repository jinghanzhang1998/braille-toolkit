"""Validation helpers for generated Braille bundles and model output."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any, Iterable

from .formats import normalize_to_ascii
from .translator import Translator


@dataclass(frozen=True)
class ValidationIssue:
    severity: str
    path: str
    message: str


def is_probably_print_english(text: str) -> bool:
    """Detect an unambiguous print-English signal in BRF model output.

    Literal digits are intentionally not used: they are valid BRF punctuation
    cells. Uppercase print letters are reliable because UEB capitals use a
    prefix cell followed by lowercase BRF letters.
    """
    return bool(re.search(r"[A-Z]", text))


def strip_trailing_print_period(text: str) -> tuple[str, bool]:
    """Remove only a trailing literal print period, retaining an audit flag."""
    normalized = re.sub(r"\.+\s*$", "", text)
    return normalized, normalized != text


def is_print_numeral_instead_of_braille(
    predicted: str,
    gold_number: str,
    grade: str,
    *,
    translator: Translator | None = None,
) -> bool:
    """Distinguish print ``204`` from its UEB numeral representation ``#bjd``."""
    if not gold_number:
        return False
    translator = translator or Translator()
    english_match = bool(
        re.search(rf"(?<!\d){re.escape(gold_number)}(?!\d)", predicted)
    )
    if not english_match:
        return False
    restored = translator.back_translate(predicted, grade, "ascii")
    braille_numbers = re.findall(r"-?\d+(?:\.\d+)?", restored)
    return gold_number not in braille_numbers


def _field_nodes(fields: dict[str, Any]) -> Iterable[tuple[str, dict[str, Any]]]:
    for name, value in fields.items():
        if isinstance(value, list):
            for index, item in enumerate(value):
                if isinstance(item, dict):
                    yield f"fields.{name}[{index}]", item
        elif isinstance(value, dict):
            yield f"fields.{name}", value


def validate_translation_bundle(
    bundle: dict[str, Any],
    *,
    path: str = "field",
    translator: Translator | None = None,
    round_trip: bool = False,
) -> list[ValidationIssue]:
    """Check non-empty output, residual LaTeX, and cross-format cell parity."""
    issues: list[ValidationIssue] = []
    normalization = bundle.get("normalization") or {}
    residuals = normalization.get("residual_commands") or []
    if residuals:
        issues.append(
            ValidationIssue("error", path, f"residual LaTeX commands: {', '.join(residuals)}")
        )

    translations = bundle.get("translations")
    if not isinstance(translations, dict) or not translations:
        return issues + [ValidationIssue("error", path, "missing translations")]

    for grade, representations in translations.items():
        grade_path = f"{path}.translations.{grade}"
        if not isinstance(representations, dict):
            issues.append(ValidationIssue("error", grade_path, "expected a format object"))
            continue
        ascii_text = representations.get("ascii")
        for fmt, text in representations.items():
            if not isinstance(text, str) or not text:
                issues.append(ValidationIssue("error", f"{grade_path}.{fmt}", "empty output"))
        if isinstance(ascii_text, str):
            for fmt in ("unicode", "dots"):
                value = representations.get(fmt)
                if isinstance(value, str) and normalize_to_ascii(value, fmt) != ascii_text:
                    issues.append(
                        ValidationIssue(
                            "error",
                            f"{grade_path}.{fmt}",
                            "does not encode the same cells as the ASCII representation",
                        )
                    )
        if round_trip and isinstance(ascii_text, str):
            active = translator or Translator()
            restored = active.back_translate(ascii_text, grade, "ascii")
            if not restored.strip():
                issues.append(ValidationIssue("error", grade_path, "empty back-translation"))
    return issues


def validate_converted_record(
    record: dict[str, Any],
    *,
    translator: Translator | None = None,
    round_trip: bool = False,
) -> list[ValidationIssue]:
    payload = record.get("braille_toolkit")
    if not isinstance(payload, dict):
        return [ValidationIssue("error", "braille_toolkit", "missing toolkit payload")]
    fields = payload.get("fields")
    if not isinstance(fields, dict) or "question" not in fields:
        return [ValidationIssue("error", "braille_toolkit.fields", "missing question field")]

    issues: list[ValidationIssue] = []
    for path, bundle in _field_nodes(fields):
        issues.extend(
            validate_translation_bundle(
                bundle,
                path=f"braille_toolkit.{path}",
                translator=translator,
                round_trip=round_trip,
            )
        )
    return issues


def assert_valid_record(record: dict[str, Any], **kwargs: Any) -> None:
    errors = [issue for issue in validate_converted_record(record, **kwargs) if issue.severity == "error"]
    if errors:
        detail = "; ".join(f"{issue.path}: {issue.message}" for issue in errors)
        raise ValueError(detail)
