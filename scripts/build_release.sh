#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
OUT="${1:-$ROOT/dist}"
STAGE="$(mktemp -d "${TMPDIR:-/tmp}/braille-toolkit-release.XXXXXX")"
PACKAGE="$STAGE/braille-toolkit"

cleanup() {
  if [[ -d "$STAGE" ]]; then
    find "$STAGE" -depth -delete
  fi
}
trap cleanup EXIT

export COPYFILE_DISABLE=1
mkdir -p "$OUT" "$PACKAGE/src" "$PACKAGE/tests" "$PACKAGE/examples" "$PACKAGE/scripts"

cp "$ROOT/README.md" "$PACKAGE/README.md"
cp "$ROOT/METHODS.md" "$PACKAGE/METHODS.md"
cp "$ROOT/PROJECT_DESCRIPTION.md" "$PACKAGE/PROJECT_DESCRIPTION.md"
cp "$ROOT/PUBLICATION_CHECKLIST.md" "$PACKAGE/PUBLICATION_CHECKLIST.md"
cp "$ROOT/RELEASE_QA_2026-08-16.md" "$PACKAGE/RELEASE_QA_2026-08-16.md"
cp "$ROOT/VERSION" "$PACKAGE/VERSION"
cp "$ROOT/pyproject.toml" "$PACKAGE/pyproject.toml"
cp "$ROOT/environment.yml" "$PACKAGE/environment.yml"
cp "$ROOT/.gitignore" "$PACKAGE/.gitignore"
cp -R "$ROOT/src/braille_toolkit" "$PACKAGE/src/braille_toolkit"
cp -R "$ROOT/tests/." "$PACKAGE/tests/"
cp -R "$ROOT/examples/." "$PACKAGE/examples/"
cp "$ROOT/scripts/build_release.sh" "$PACKAGE/scripts/build_release.sh"

find "$PACKAGE" -type f -name '*.pyc' -delete
find "$PACKAGE" -depth -type d -name '__pycache__' -delete
find "$PACKAGE" -type f -name '.DS_Store' -delete
find "$PACKAGE" -type f -name '._*' -delete

PYTHONPATH="$PACKAGE/src" python3 -m py_compile "$PACKAGE"/src/braille_toolkit/*.py
PYTHONPATH="$PACKAGE/src" python3 -m unittest discover -s "$PACKAGE/tests" -v

if grep -rniE \
  '(jinghaz|jinghanz|/Users/|/home/|/scratch/|palmetto|clemson|profile_name|AKIA[0-9A-Z]{16}|827410396081)' \
  "$PACKAGE" --include='*.py' --include='*.md' --include='*.yml' --include='*.json'; then
  echo 'ERROR: public toolkit leak scan found a blocked pattern' >&2
  exit 1
fi

find "$PACKAGE" -type f -name '*.pyc' -delete
find "$PACKAGE" -depth -type d -name '__pycache__' -delete

TAR_PATH="$OUT/braille-toolkit-source.tar.gz"
ZIP_PATH="$OUT/braille-toolkit-source.zip"
find "$OUT" -maxdepth 1 -type f \( \
  -name 'braille-toolkit-source.tar.gz' -o \
  -name 'braille-toolkit-source.zip' -o \
  -name 'braille_toolkit-*.whl' -o \
  -name 'SHA256SUMS' \
\) -delete

tar -czf "$TAR_PATH" -C "$STAGE" braille-toolkit
(
  cd "$STAGE"
  zip -q -r "$ZIP_PATH" braille-toolkit -x '*/__pycache__/*' '*.pyc' '*.DS_Store'
)

python3 -m pip wheel "$PACKAGE" --no-deps --wheel-dir "$OUT"

python3 - "$TAR_PATH" "$ZIP_PATH" <<'PY'
import sys
import tarfile
import zipfile
from pathlib import PurePosixPath


def validate(names, archive):
    seen = set()
    folded = {}
    for name in names:
        path = PurePosixPath(name)
        if path.is_absolute() or ".." in path.parts:
            raise SystemExit(f"{archive}: unsafe path {name!r}")
        if not path.parts or path.parts[0] != "braille-toolkit":
            raise SystemExit(f"{archive}: member outside package root {name!r}")
        normalized = path.as_posix().rstrip("/")
        if normalized in seen:
            raise SystemExit(f"{archive}: duplicate member {name!r}")
        seen.add(normalized)
        key = normalized.casefold()
        if key in folded and folded[key] != normalized:
            raise SystemExit(
                f"{archive}: case collision {folded[key]!r} and {normalized!r}"
            )
        folded[key] = normalized


tar_path, zip_path = sys.argv[1:]
with tarfile.open(tar_path, "r:gz") as archive:
    members = archive.getmembers()
    validate((member.name for member in members), tar_path)
    links = [member.name for member in members if member.issym() or member.islnk()]
    if links:
        raise SystemExit(f"{tar_path}: links are not allowed: {links}")

with zipfile.ZipFile(zip_path) as archive:
    validate((item.filename for item in archive.infolist()), zip_path)

print("Archive safety OK")
PY

(
  cd "$OUT"
  shasum -a 256 braille-toolkit-source.tar.gz braille-toolkit-source.zip \
    braille_toolkit-*.whl > SHA256SUMS
)

printf '%s\n' 'Braille Toolkit release candidate built:'
du -h "$TAR_PATH" "$ZIP_PATH" "$OUT"/braille_toolkit-*.whl
cat "$OUT/SHA256SUMS"
