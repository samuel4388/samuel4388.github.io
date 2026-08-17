#!/bin/sh
set -eu

PROJECT_ROOT=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
QUARTO_BIN=$("$PROJECT_ROOT/scripts/check-quarto.sh")
PLAN_PATH=$("$PROJECT_ROOT/scripts/resolve-plan-path.sh")
OUTPUT_DIR=${PUBLIC_OUTPUT_DIR:-"$PROJECT_ROOT/docs"}

"$PROJECT_ROOT/scripts/setup-local-env.sh"
cd "$PROJECT_ROOT"
"$QUARTO_BIN" render --output-dir "$OUTPUT_DIR"
"$PROJECT_ROOT/.venv/bin/python" "$PROJECT_ROOT/scripts/normalize-build-text.py" \
  "$OUTPUT_DIR"
"$PROJECT_ROOT/.venv/bin/python" "$PROJECT_ROOT/scripts/check-public-privacy.py" \
  --site "$OUTPUT_DIR" \
  --data "$PLAN_PATH"
