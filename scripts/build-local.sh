#!/bin/sh
set -eu

PROJECT_ROOT=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
QUARTO_BIN=$("$PROJECT_ROOT/scripts/check-quarto.sh")
PLAN_PATH=$("$PROJECT_ROOT/scripts/resolve-plan-path.sh")

"$PROJECT_ROOT/scripts/setup-local-env.sh"
cd "$PROJECT_ROOT"
"$PROJECT_ROOT/.venv/bin/python" -c \
  'from pathlib import Path; import sys; from local_plan.plan_store import PlanStore; PlanStore(Path(sys.argv[1])).load()' \
  "$PLAN_PATH"
"$QUARTO_BIN" render --profile local
"$PROJECT_ROOT/.venv/bin/python" "$PROJECT_ROOT/scripts/normalize-build-text.py" \
  "$PROJECT_ROOT/.local-build"
