"""Command-line interface for Braille Toolkit."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Sequence

from .errors import BrailleToolkitError
from .formats import FORMATS, GRADES
from .records import (
    ConversionConfig,
    convert_jsonl,
    convert_text,
    detect_task,
    read_jsonl,
)
from .translator import Translator
from .validation import validate_converted_record


def _selections(value: str, choices: tuple[str, ...]) -> tuple[str, ...]:
    return choices if value == "all" else (value,)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="braille-toolkit",
        description="Task-aware math and QA conversion to English UEB.",
    )
    commands = parser.add_subparsers(dest="command", required=True)

    text_parser = commands.add_parser("text", help="Translate one text value")
    text_parser.add_argument("text")
    text_parser.add_argument("--task", choices=("auto", "math", "qa"), default="auto")
    text_parser.add_argument("--grade", choices=(*GRADES, "all"), default="all")
    text_parser.add_argument("--format", choices=(*FORMATS, "all"), default="all")
    text_parser.add_argument("--strict-math", action="store_true")
    text_parser.add_argument("--json", action="store_true", dest="as_json")

    convert_parser = commands.add_parser("convert", help="Convert a JSONL dataset")
    convert_parser.add_argument("input", type=Path)
    convert_parser.add_argument("output", type=Path)
    convert_parser.add_argument("--task", choices=("auto", "math", "qa"), default="auto")
    convert_parser.add_argument("--grade", choices=(*GRADES, "all"), default="all")
    convert_parser.add_argument("--format", choices=(*FORMATS, "all"), default="all")
    convert_parser.add_argument("--question-field")
    convert_parser.add_argument("--strict-math", action="store_true")
    convert_parser.add_argument("--no-answers", action="store_true")
    convert_parser.add_argument("--no-solutions", action="store_true")
    convert_parser.add_argument("--no-choice-labels", action="store_true")

    validate_parser = commands.add_parser("validate", help="Validate converted JSONL")
    validate_parser.add_argument("input", type=Path)
    validate_parser.add_argument("--round-trip", action="store_true")

    commands.add_parser("self-test", help="Check liblouis and the UEB tables")
    return parser


def _text_command(args: argparse.Namespace, translator: Translator) -> int:
    task = args.task
    if task == "auto":
        task = detect_task({}, args.text)
    payload = convert_text(
        args.text,
        task=task,
        translator=translator,
        grades=_selections(args.grade, GRADES),
        formats=_selections(args.format, FORMATS),
        strict_math=args.strict_math,
    )
    if args.as_json or args.grade == "all" or args.format == "all":
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        print(payload["translations"][args.grade][args.format])
    return 0


def _convert_command(args: argparse.Namespace, translator: Translator) -> int:
    config = ConversionConfig(
        task=args.task,
        grades=_selections(args.grade, GRADES),
        formats=_selections(args.format, FORMATS),
        strict_math=args.strict_math,
        question_field=args.question_field,
        include_answers=not args.no_answers,
        include_solutions=not args.no_solutions,
        include_choice_labels=not args.no_choice_labels,
    )
    count = convert_jsonl(args.input, args.output, config, translator=translator)
    print(f"Converted {count} records -> {args.output}")
    return 0


def _validate_command(args: argparse.Namespace, translator: Translator) -> int:
    records = 0
    issues = []
    for index, record in enumerate(read_jsonl(args.input)):
        records += 1
        for issue in validate_converted_record(
            record,
            translator=translator,
            round_trip=args.round_trip,
        ):
            issues.append((index, issue))
    for index, issue in issues[:50]:
        print(
            f"{args.input}:{index + 1}: {issue.severity}: "
            f"{issue.path}: {issue.message}",
            file=sys.stderr,
        )
    if len(issues) > 50:
        print(f"... {len(issues) - 50} additional issues", file=sys.stderr)
    errors = sum(issue.severity == "error" for _, issue in issues)
    print(f"Validated {records} records: errors={errors} issues={len(issues)}")
    return 1 if errors else 0


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    translator = Translator()
    try:
        if args.command == "text":
            return _text_command(args, translator)
        if args.command == "convert":
            return _convert_command(args, translator)
        if args.command == "validate":
            return _validate_command(args, translator)
        translator.self_test()
        print(f"liblouis self-test passed (version {translator.version()})")
        return 0
    except (BrailleToolkitError, OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
