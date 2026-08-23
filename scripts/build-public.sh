#!/bin/sh
set -eu

PROJECT_ROOT=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
QUARTO_BIN=$("$PROJECT_ROOT/scripts/check-quarto.sh")
OUTPUT_DIR=${PUBLIC_OUTPUT_DIR:-"$PROJECT_ROOT/docs"}

cd "$PROJECT_ROOT"
"$QUARTO_BIN" render --output-dir "$OUTPUT_DIR"
python3 "$PROJECT_ROOT/scripts/normalize-build-text.py" \
  "$OUTPUT_DIR"
python3 "$PROJECT_ROOT/scripts/check-rendered-site.py" \
  --site "$OUTPUT_DIR" \
  --project "$PROJECT_ROOT"
