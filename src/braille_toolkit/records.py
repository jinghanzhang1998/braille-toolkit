"""Task-aware conversion of math and QA records."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable, Iterator

from .errors import RecordSchemaError
from .formats import FORMATS, GRADES, normalize_format, normalize_grade
from .math import ResidualHandler, contains_math_markup, normalize_math_text
from .translator import Translator


SCHEMA_VERSION = "1.0"
TASKS = ("auto", "math", "qa")


@dataclass(frozen=True)
class ConversionConfig:
    """Controls task detection, normalization, and emitted representations."""

    task: str = "auto"
    grades: tuple[str, ...] = GRADES
    formats: tuple[str, ...] = FORMATS
    strict_math: bool = False
    question_field: str | None = None
    include_answers: bool = True
    include_solutions: bool = True
    include_choice_labels: bool = True
    residual_handler: ResidualHandler | None = None

    def normalized(self) -> "ConversionConfig":
        task = self.task.lower()
        if task not in TASKS:
            raise ValueError(f"Unsupported task: {self.task!r}")
        return ConversionConfig(
            task=task,
            grades=tuple(normalize_grade(grade) for grade in self.grades),
            formats=tuple(normalize_format(fmt) for fmt in self.formats),
            strict_math=self.strict_math,
            question_field=self.question_field,
            include_answers=self.include_answers,
            include_solutions=self.include_solutions,
            include_choice_labels=self.include_choice_labels,
            residual_handler=self.residual_handler,
        )


@dataclass(frozen=True)
class Choice:
    label: str
    text: str

    def rendered(self, include_label: bool = True) -> str:
        if not include_label:
            return self.text
        if re.match(r"^[A-Za-z][).:]\s+", self.text):
            return self.text
        return f"{self.label}) {self.text}"


def _as_text(value: Any) -> str:
    if isinstance(value, str):
        return value
    if value is None:
        return ""
    return str(value)


def resolve_question(record: dict[str, Any], explicit_field: str | None = None) -> tuple[str, str]:
    candidates = (explicit_field,) if explicit_field else ("question", "problem", "prompt")
    for key in candidates:
        if key and key in record and _as_text(record[key]).strip():
            return key, _as_text(record[key])
    raise RecordSchemaError("Record has no usable question, problem, or prompt field.")


def extract_answers(record: dict[str, Any]) -> tuple[str | None, list[str]]:
    for key in ("golden_answers", "answers", "answer"):
        if key not in record or record[key] is None:
            continue
        value = record[key]
        values = value if isinstance(value, list) else [value]
        answers = [_as_text(item) for item in values if _as_text(item).strip()]
        if answers:
            return key, answers
    return None, []


def extract_choices(record: dict[str, Any]) -> tuple[str | None, list[Choice]]:
    source_key: str | None = None
    raw: Any = record.get("choices")
    if raw:
        source_key = "choices"
    else:
        metadata = record.get("metadata")
        if isinstance(metadata, dict) and metadata.get("choices"):
            raw = metadata["choices"]
            source_key = "metadata.choices"

    if not isinstance(raw, list):
        return source_key, []

    choices: list[Choice] = []
    for index, item in enumerate(raw):
        default_label = chr(ord("A") + index) if index < 26 else str(index + 1)
        if isinstance(item, dict):
            label = _as_text(item.get("label") or item.get("key") or default_label)
            text = _as_text(item.get("text") or item.get("value") or item.get("answer"))
        else:
            label = default_label
            text = _as_text(item)
        if text.strip():
            choices.append(Choice(label=label, text=text))
    return source_key, choices


def detect_task(record: dict[str, Any], question: str) -> str:
    """Infer math versus QA from schema and markup without dataset-name rules."""
    if "problem" in record or "solution" in record or contains_math_markup(question):
        return "math"
    return "qa"


def convert_text(
    text: str,
    *,
    task: str,
    translator: Translator,
    grades: Iterable[str] = GRADES,
    formats: Iterable[str] = FORMATS,
    strict_math: bool = False,
    residual_handler: ResidualHandler | None = None,
) -> dict[str, Any]:
    """Normalize and translate one task field with provenance."""
    should_normalize = task == "math" or contains_math_markup(text)
    normalized = normalize_math_text(
        text,
        strict=strict_math,
        residual_handler=residual_handler,
    ) if should_normalize else None
    clean_text = normalized.text if normalized else text.strip()

    translations: dict[str, dict[str, str]] = {}
    for grade in grades:
        normalized_grade = normalize_grade(grade)
        translations[normalized_grade] = {
            normalize_format(fmt): translator.translate(clean_text, normalized_grade, fmt)
            for fmt in formats
        }

    normalization = {
        "had_math": bool(normalized and normalized.had_math),
        "rules_applied": list(normalized.rules_applied) if normalized else [],
        "residual_commands": list(normalized.residual_commands) if normalized else [],
        "used_fallback": bool(normalized and normalized.used_fallback),
    }
    return {
        "source": text,
        "normalized": clean_text,
        "normalization": normalization,
        "translations": translations,
    }


def convert_record(
    record: dict[str, Any],
    config: ConversionConfig | None = None,
    *,
    translator: Translator | None = None,
) -> dict[str, Any]:
    """Return the original record plus a namespaced Braille Toolkit payload."""
    config = (config or ConversionConfig()).normalized()
    translator = translator or Translator()
    question_key, question = resolve_question(record, config.question_field)
    task = detect_task(record, question) if config.task == "auto" else config.task

    fields: dict[str, Any] = {
        "question": {
            "source_key": question_key,
            **convert_text(
                question,
                task=task,
                translator=translator,
                grades=config.grades,
                formats=config.formats,
                strict_math=config.strict_math,
                residual_handler=config.residual_handler,
            ),
        }
    }

    choice_key, choices = extract_choices(record)
    if choices:
        fields["choices"] = [
            {
                "source_key": choice_key,
                "label": choice.label,
                **convert_text(
                    choice.rendered(config.include_choice_labels),
                    task=task,
                    translator=translator,
                    grades=config.grades,
                    formats=config.formats,
                    strict_math=config.strict_math,
                    residual_handler=config.residual_handler,
                ),
            }
            for choice in choices
        ]

    answer_key, answers = extract_answers(record)
    if config.include_answers and answers:
        fields["answers"] = [
            {
                "source_key": answer_key,
                **convert_text(
                    answer,
                    task=task,
                    translator=translator,
                    grades=config.grades,
                    formats=config.formats,
                    strict_math=config.strict_math,
                    residual_handler=config.residual_handler,
                ),
            }
            for answer in answers
        ]

    if config.include_solutions and _as_text(record.get("solution")).strip():
        fields["solution"] = {
            "source_key": "solution",
            **convert_text(
                _as_text(record["solution"]),
                task="math",
                translator=translator,
                grades=config.grades,
                formats=config.formats,
                strict_math=config.strict_math,
                residual_handler=config.residual_handler,
            ),
        }

    output = dict(record)
    output["braille_toolkit"] = {
        "schema_version": SCHEMA_VERSION,
        "task": task,
        "grades": list(config.grades),
        "formats": list(config.formats),
        "fields": fields,
    }
    return output


def read_jsonl(path: str | Path) -> Iterator[dict[str, Any]]:
    with Path(path).open(encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, 1):
            if not line.strip():
                continue
            value = json.loads(line)
            if not isinstance(value, dict):
                raise RecordSchemaError(f"{path}:{line_number}: expected a JSON object")
            yield value


def convert_jsonl(
    input_path: str | Path,
    output_path: str | Path,
    config: ConversionConfig | None = None,
    *,
    translator: Translator | None = None,
) -> int:
    """Stream a JSONL dataset through ``convert_record``."""
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    translator = translator or Translator()
    count = 0
    with output_path.open("w", encoding="utf-8") as handle:
        for record in read_jsonl(input_path):
            converted = convert_record(record, config, translator=translator)
            handle.write(json.dumps(converted, ensure_ascii=False) + "\n")
            count += 1
    return count
