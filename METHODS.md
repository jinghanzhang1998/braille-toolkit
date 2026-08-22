# Braille Toolkit methods

This document describes the conversion and validation methods extracted from the development of
BrailleBench. The goal is to make the reusable methodology explicit rather than hiding it inside a
dataset-specific script.

## 1. Task-aware preprocessing

The toolkit separates source interpretation from Braille translation:

```text
source record
  -> task and field resolution
  -> task-aware normalization
  -> liblouis UEB translation
  -> representation synchronization
  -> validation and audit metadata
```

The original source record is never overwritten. Every transformed field stores its source text,
normalized text, rule trace, residual commands, and translations.

## 2. Mathematical content optimization

### Problem

Passing raw LaTeX directly to an English Braille translator exposes command names and braces as
ordinary prose. Nested expressions may also lose grouping, producing text that is difficult to
interpret and hard to compare across datasets.

### Method

`math.py` performs deterministic linearization before UEB translation:

| Source construct | Linearized form |
|---|---|
| `\frac{a}{b}`, `\dfrac`, `\tfrac`, `\cfrac` | `(a)/(b)` |
| `\sqrt{x}` | `sqrt(x)` |
| `\sqrt[n]{x}` | `root(n, x)` |
| `x^{2}`, `x_{i}` | `x^(2)`, `x_(i)` |
| `\binom{n}{k}` | `C(n,k)` |
| `\cdot`, `\times`, `\div` | `*`, `*`, `/` |
| `\leq`, `\geq`, `\neq` | `<=`, `>=`, `!=` |
| `\sum`, `\prod`, `\int` | `sum`, `product`, `integral` |
| `\pmod{n}` | `(mod n)` |
| `\boxed{x}`, `\framebox{x}` | `x` |

Balanced patterns are applied repeatedly from the inside out. This handles nested fractions and
wrappers without requiring a hosted model for routine expressions.

Unknown commands are retained and listed as residuals. Strict mode fails instead of silently
removing them. For genuinely complex expressions, callers may inject a parser or model-backed
residual handler; that decision remains outside the toolkit and is recorded by `used_fallback`.

### Deliberate scope

This method preserves reasoning content as linearized plain math before English UEB translation.
It does not implement semantic MathML, spatial layout, or Nemeth Code.

## 3. QA content optimization

### Problem

QA datasets use incompatible schemas. Choices may be direct strings or metadata dictionaries;
answer fields may contain one value or multiple aliases. A generic text-only converter can drop
option labels or translate the question while forgetting the gold answer.

### Method

`records.py` resolves and preserves:

- `question`, `problem`, and `prompt` source fields;
- direct `choices` and FlashRAG-style `metadata.choices`;
- labels and choice text as one translated unit, such as `A) bank`;
- `golden_answers`, `answers`, and `answer` without collapsing aliases;
- optional solutions and math embedded inside otherwise QA-oriented fields.

The resulting payload is namespaced under `braille_toolkit`, leaving source keys untouched and
making the transformation reversible at the record level.

## 4. Synchronized representations

All translations originate from the same normalized text and UEB grade. The toolkit exposes:

- Braille ASCII/BRF for model prompts and plain-text storage;
- Unicode Braille Patterns for display and Unicode-native models;
- dot-number notation for representation-controlled experiments.

Dot notation is derived from Unicode Braille cells. Validation maps Unicode and dots back to BRF
and requires cell-for-cell parity whenever all representations are present. The blank Braille cell
is represented as `0` in dot notation.

## 5. Fail-closed translation and round-trip checks

An incorrect liblouis path can otherwise produce plausible-looking text and silently contaminate a
dataset. `Translator.self_test()` checks a known Grade 1 translation and Grade 1/Grade 2
round-trips before large conversion jobs. Translation and back-translation raise typed errors;
they never return the input as a fallback.

## 6. Model-output validation optimizations

The validation helpers encode several Braille ASCII edge cases:

1. **Do not classify all literal digits as English.** Digits `0-9` are valid BRF punctuation
   cells; Braille numerals use `#` plus letters `a-j`.
2. **Use uppercase as a conservative print-English signal.** UEB capitals are represented with a
   prefix cell and lowercase BRF letters, so literal `A-Z` is unambiguous.
3. **Read math output both ways.** A print answer `204` can match the gold as English while failing
   when back-translated as Braille; UEB `#bjd` behaves in the opposite way.
4. **Protect legal edge cells.** BRF `*`, `$`, `.`, and digits can be meaningful cells and are not
   stripped as if they were Markdown or English punctuation.
5. **Keep stylistic normalization auditable.** Removing a trailing print sentence period is a
   separate helper that returns both normalized text and a `changed` flag; it is not hidden inside
   extraction.

These rules are intentionally conservative because lowercase English and Grade 1 BRF can be
identical. The toolkit reports reliable errors without claiming perfect language identification.

## 7. Reproducibility metadata

For published conversions, record:

- Braille Toolkit version;
- liblouis version;
- UEB table names/revisions;
- selected task mode, grades, and formats;
- strict-math setting;
- whether a residual handler was used;
- any post-conversion human review.
