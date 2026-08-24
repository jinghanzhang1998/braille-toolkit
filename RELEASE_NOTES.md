# Braille Toolkit 0.1.0

Released: 2026-08-24

Braille Toolkit 0.1.0 is the first public release of the standalone conversion and validation
library developed for BrailleBench.

## Included

- Deterministic LaTeX and mathematical-text linearization.
- Math- and QA-aware JSONL schema conversion.
- UEB Grade 1 and Grade 2 translation through liblouis.
- Synchronized Braille ASCII, Unicode Braille, and dot-number output.
- Residual-command reporting and strict failure for unsupported mathematical input.
- Cross-format parity, round-trip, and model-output validation helpers.
- Command-line interface, Python API, examples, tests, and installable wheel support.

## Verified release scope

- Python 3.10 through 3.13.
- liblouis 3.38.0 native integration tests.
- Math and QA example conversion with round-trip validation.
- Fresh wheel build and installed console entry point.

The toolkit produces linearized mathematical content in English UEB. It does not implement Nemeth
Code and does not claim accessibility certification.
