#!/usr/bin/env bash
# Tests of this fork (see README.md, «نسخهٔ Mahan»):
#   1. builds upstream solunar2 at 50bc81c (from this repository's own
#      history) and this tree, in a temporary directory;
#   2. tests/compare_upstream.py: everything upstream printed is unchanged,
#      except the moon distance (now Meeus) and the line that depends on it;
#   3. tests/compare_ephem.py: transits, declination and distance against
#      PyEphem - skipped, saying so, when `import ephem` fails
#      (pip install ephem).
#
#   bash tests/run.sh [year]        (default: the current year)
#
# Needs git, make, a C compiler and python3. Touches nothing outside a
# temporary directory: this tree is copied there before it is built.
set -euo pipefail

UPSTREAM_COMMIT=50bc81c
YEAR="${1:-$(date +%Y)}"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT

echo "== upstream ${UPSTREAM_COMMIT}"
mkdir -p "$WORK/upstream"
git -C "$ROOT" archive "$UPSTREAM_COMMIT" | tar -x -C "$WORK/upstream"
make -C "$WORK/upstream" -s >/dev/null 2>"$WORK/upstream.log" \
  || { cat "$WORK/upstream.log"; exit 1; }

echo "== this tree"
mkdir -p "$WORK/fork"
tar -C "$ROOT" --exclude=./.git --exclude=./build --exclude=./solunar \
  --exclude='*.a' --exclude='*.o' -c . | tar -x -C "$WORK/fork"
make -C "$WORK/fork" -s >/dev/null 2>"$WORK/fork.log" \
  || { cat "$WORK/fork.log"; exit 1; }
if grep -i 'warning' "$WORK/fork.log"; then
  echo "FAIL: the build printed warnings"; exit 1
fi
# upstream's --version exits non-zero; only its first line is wanted
"$WORK/fork/solunar" --version 2>&1 | head -1 || true

echo "== compare with upstream, ${YEAR}"
python3 "$ROOT/tests/compare_upstream.py" \
  "$WORK/upstream/solunar" "$WORK/fork/solunar" --year "$YEAR"

echo "== compare with PyEphem, ${YEAR}"
if python3 -c 'import ephem' 2>/dev/null; then
  python3 "$ROOT/tests/compare_ephem.py" "$WORK/fork/solunar" --year "$YEAR"
else
  echo "skip: PyEphem is not installed (pip install ephem)"
fi

echo "== all passed"
