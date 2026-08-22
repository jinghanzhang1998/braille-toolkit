# Braille Toolkit release-candidate QA

Date: 2026-08-16  
Version: `0.1.0-rc1`

## Scope reviewed

- Standalone `src/` package with no imports from BrailleBench.
- Provider-neutral math preprocessing with no network calls.
- Task-aware math and QA JSONL conversion.
- UEB Grade 1 and Grade 2 translation through liblouis.
- Braille ASCII, Unicode Braille, and dot-number representations.
- Format parity, back-translation, and model-output validation helpers.
- CLI, source archives, and installable wheel.

## Tests completed

- 15 unit and integration tests passed with real liblouis 3.38.0.
- Known Grade 1 translation and Grade 1/Grade 2 round-trip self-tests passed.
- Nested fraction normalization, residual-command reporting, strict failure, and caller-supplied
  fallback behavior passed.
- Direct QA choices, metadata choices, labels, multiple answers, and solution fields passed.
- Cross-format cell parity passed for ASCII, Unicode, and dots.
- Math and QA example JSONL files converted successfully and passed round-trip validation.
- The wheel built successfully, installed into a fresh virtual environment, and imported through
  its installed console entry point.

## Packaging checks

- The source tarball and ZIP expand under one `braille-toolkit/` directory.
- Archive paths are relative and contain no traversal, symlinks, hard links, duplicate paths, or
  case collisions.
- Bytecode caches, macOS metadata, benchmark data, experiment results, model clients, credentials,
  provider profiles, and private infrastructure paths are excluded.
- Artifact hashes are written to `dist/SHA256SUMS` by `scripts/build_release.sh`.

## Remaining publication decisions

- Select and add a code license.
- Add authors, repository URL, and citation metadata.
- Confirm the final public project/package name.
- Request review by a qualified Braille reader before accessibility-critical production claims.
- Keep the math scope explicit: linearized mathematical text in English UEB, not Nemeth Code.
