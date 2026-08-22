"""Task-aware utilities for converting math and QA data to English UEB."""

from .formats import (
    FORMATS,
    GRADES,
    ascii_to_unicode,
    dots_to_ascii,
    dots_to_unicode,
    normalize_to_ascii,
    unicode_to_ascii,
    unicode_to_dots,
)
from .math import MathNormalizationResult, normalize_math_text, preprocess_math
from .records import ConversionConfig, convert_jsonl, convert_record, convert_text
from .translator import Translator
from .validation import validate_converted_record, validate_translation_bundle

__all__ = [
    "FORMATS",
    "GRADES",
    "ConversionConfig",
    "MathNormalizationResult",
    "Translator",
    "ascii_to_unicode",
    "convert_jsonl",
    "convert_record",
    "convert_text",
    "dots_to_ascii",
    "dots_to_unicode",
    "normalize_math_text",
    "normalize_to_ascii",
    "preprocess_math",
    "unicode_to_ascii",
    "unicode_to_dots",
    "validate_converted_record",
    "validate_translation_bundle",
]

__version__ = "0.1.0-rc1"
