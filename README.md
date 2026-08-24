# Braille Toolkit

Braille Toolkit is a task-aware Python library for converting mathematical reasoning and
question-answering datasets into parallel Unified English Braille (UEB) representations. It
combines deterministic math normalization, QA schema preservation, liblouis Grade 1/Grade 2
translation, synchronized Braille ASCII/Unicode/dot output, and fail-closed validation.

The toolkit was developed while building BrailleBench, but it is independent of the benchmark:
it does not include benchmark data, model clients, evaluation results, or provider credentials.
Version `0.1.0` is the first public release.

## Why this is more than a liblouis wrapper

Raw reasoning data is rarely ready for direct Braille translation. Mathematical datasets contain
LaTeX, nested expressions, answer boxes, and solution markup. QA datasets use inconsistent fields
for questions, options, and multiple gold answers. Model-generated Braille also creates validation
ambiguities because printable English and Braille ASCII share characters.

Braille Toolkit adds five reusable layers:

1. **Math-aware preprocessing.** Common LaTeX is linearized into explicit plain ASCII math before
   translation, including nested fractions, roots, powers, subscripts, relations, Greek letters,
   large operators, modulo expressions, and answer boxes.
2. **QA-aware record conversion.** Questions, direct or metadata-based choices, option labels,
   single/multiple answers, and solutions are preserved in a stable namespaced schema.
3. **Representation parity.** Every field can be emitted as Braille ASCII (BRF), Unicode Braille,
   and dot-number notation for UEB Grade 1 and Grade 2.
4. **Fail-closed validation.** Unsupported LaTeX remains visible, broken liblouis table setups fail
   a known round-trip self-test, and cross-format cell mismatches are reported.
5. **Auditable output.** Original text, normalized text, applied rule names, residual commands,
   fallback use, and all translations are retained together.

See [METHODS.md](METHODS.md) for the rationale and exact optimization layers.

## Scope

The math pipeline converts LaTeX into a readable linearized expression and then translates that
text through English UEB tables. It is **not a Nemeth Code translator** and should not be described
as one. The current release supports English UEB only.

## Installation

Python 3.10-3.13 is supported. The recommended installation uses conda-forge because liblouis has a
native library, Python bindings, and translation tables:

```bash
conda env create -f environment.yml
conda activate braille-toolkit
export LOUIS_TABLEPATH="$CONDA_PREFIX/share/liblouis/tables"
braille-toolkit self-test
```

For an existing environment, install liblouis and its Python bindings first, then install this
project:

```bash
python -m pip install -e .
braille-toolkit self-test
```

## Quick start

Translate one math expression into both grades and all formats:

```bash
braille-toolkit text 'Compute $\frac{3}{4} + \sqrt{9}$.' \
  --task math \
  --grade all \
  --format all \
  --json
```

Translate one QA answer to Grade 2 Braille ASCII:

```bash
braille-toolkit text 'bank' --task qa --grade grade2 --format ascii
```

Convert a JSONL dataset:

```bash
braille-toolkit convert examples/math.jsonl converted/math.jsonl \
  --task math \
  --grade all \
  --format all \
  --strict-math

braille-toolkit validate converted/math.jsonl --round-trip
```

## Python API

### Text and math normalization

```python
from braille_toolkit import Translator, normalize_math_text

result = normalize_math_text(
    r"Solve $\frac{\frac{1}{2}}{3} + x^{2}$.",
    strict=True,
)
print(result.text)
# Solve ((1)/(2))/(3) + x^(2).

translator = Translator()
print(translator.translate(result.text, "grade1", "ascii"))
print(translator.translate(result.text, "grade2", "unicode"))
```

### Convert a structured record

```python
from braille_toolkit import ConversionConfig, convert_record

record = {
    "question": "Where would someone deposit a paycheck?",
    "metadata": {
        "choices": [
            {"label": "A", "text": "bank"},
            {"label": "B", "text": "library"},
        ]
    },
    "golden_answers": ["bank"],
}

converted = convert_record(
    record,
    ConversionConfig(task="qa"),
)
```

The original record remains unchanged. Toolkit output is added under `braille_toolkit`:

```text
braille_toolkit
  schema_version
  task
  grades
  formats
  fields
    question
      source
      normalized
      normalization
      translations
        grade1
          ascii
          unicode
          dots
        grade2
          ascii
          unicode
          dots
    choices[]
    answers[]
    solution
```

## Math residual handling

Unknown LaTeX commands are not silently deleted. Non-strict mode records them under
`normalization.residual_commands`; strict mode raises `ResidualLatexError`.

A project may inject its own deterministic parser, local model, or hosted model as a residual
handler. The public toolkit never selects a provider or sends data externally:

```python
from braille_toolkit.math import normalize_math_text

def my_complex_math_cleaner(source: str) -> str:
    return source  # Replace with a parser or service controlled by the caller.

result = normalize_math_text(
    source,
    strict=True,
    residual_handler=my_complex_math_cleaner,
)
```

## QA schemas

The converter recognizes:

- questions in `question`, `problem`, or `prompt`;
- choices in `choices` or `metadata.choices`;
- choice dictionaries using `label`/`key` plus `text`/`value`/`answer`;
- gold answers in `golden_answers`, `answers`, or `answer`;
- optional mathematical `solution` fields.

Choice labels are included by default so option identity is not lost during translation. Use
`--no-choice-labels` only when the downstream task explicitly excludes labels.

## Validation helpers

`braille_toolkit.validation` includes reusable checks discovered during BrailleBench development:

- cross-format normalization to a shared BRF cell sequence;
- fail-closed back-translation;
- uppercase print-English detection without treating valid BRF digit cells as English;
- math-specific detection of a print numeral such as `204` versus UEB `#bjd`;
- separate, auditable handling of a trailing print sentence period.

These helpers support evaluation and data QA, but they do not replace human review for
accessibility-critical publication.

## Development

Run tests that do not require liblouis:

```bash
PYTHONPATH=src python -m unittest discover -s tests -v
```

With liblouis installed, the same command also runs native Grade 1/Grade 2 integration tests.

## Project structure

```text
src/braille_toolkit/
  math.py          deterministic LaTeX and math normalization
  formats.py       BRF, Unicode Braille, and dot-number conversion
  translator.py    lazy, fail-closed liblouis interface
  records.py       math/QA schema detection and JSONL conversion
  validation.py    format parity and model-output validation helpers
  cli.py           text, convert, validate, and self-test commands
tests/              unit and native integration tests
examples/           minimal math and QA JSONL inputs
METHODS.md          design rationale and optimization details
LICENSE             MIT license
CITATION.cff        machine-readable citation metadata
RELEASE_NOTES.md    versioned release summary
```

## Limitations

- English UEB Grade 1 and Grade 2 only.
- Linearized math in UEB, not Nemeth Code.
- Complex or unusual LaTeX may require a caller-supplied residual handler.
- Grade 2 back-translation is context-sensitive and may not reproduce source typography exactly.
- Braille ASCII and lowercase print English overlap, so output-language detection is intentionally
  conservative.
- Translation behavior can vary with the liblouis version and table revision; record both in
  published datasets.

## Citation

Please cite the versioned repository release until the associated BrailleBench paper record is
available:

```bibtex
@software{zhang2026brailletoolkit,
  author    = {Jinghan Zhang},
  title     = {Braille Toolkit},
  year      = {2026},
  version   = {0.1.0},
  publisher = {GitHub},
  url       = {https://github.com/jinghanzhang1998/braille-toolkit}
}
```

GitHub-compatible metadata is provided in [CITATION.cff](CITATION.cff).

## License

Braille Toolkit is released under the [MIT License](LICENSE). Liblouis and its tables retain their
own upstream licenses and are not bundled in this repository.
