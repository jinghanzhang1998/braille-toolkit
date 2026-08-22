# Project description

## GitHub About text

Task-aware math and QA conversion to Unified English Braille, with deterministic LaTeX
linearization, synchronized BRF/Unicode/dot output, and fail-closed liblouis validation.

## Short description

Braille Toolkit is a reusable Python library for converting mathematical reasoning and
question-answering datasets into parallel Grade 1 and Grade 2 Unified English Braille. It adds the
preprocessing, schema preservation, representation conversion, and validation layers that are
missing from a direct liblouis call.

## Extended description

Braille Toolkit was developed from the data-engineering and validation methods used to construct
BrailleBench. It normalizes common LaTeX into explicit linearized math, preserves heterogeneous QA
schemas including labeled choices and multiple gold answers, and translates every field into
Braille ASCII, Unicode Braille, and dot-number notation using liblouis UEB tables. The toolkit also
provides round-trip checks and conservative model-output validation that respects valid Braille
ASCII punctuation cells.

The project is designed for benchmark builders, accessibility researchers, and model evaluators
who need reproducible parallel Braille data. It is provider-neutral and performs no hidden network
calls. Its mathematical output is linearized English UEB rather than Nemeth Code.

## Suggested topics

`braille`, `ueb`, `liblouis`, `accessibility`, `nlp`, `datasets`, `llm-evaluation`,
`mathematical-reasoning`, `question-answering`

## Core claims that are safe to make

- Converts math and QA JSONL records through a task-aware pipeline.
- Supports UEB Grade 1 and Grade 2 through liblouis.
- Emits Braille ASCII, Unicode Braille, and dot-number representations.
- Preserves original text and transformation provenance.
- Detects residual LaTeX and broken translation environments instead of silently continuing.

## Claims to avoid

- Do not call the current math output Nemeth Code.
- Do not claim support for non-English Braille languages.
- Do not describe conservative BRF-versus-English checks as perfect language detection.
- Do not claim accessibility certification or replace review by a qualified Braille reader.
