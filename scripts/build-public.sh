#!/bin/sh
set -eu
ROOT=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
cd "$ROOT"
QUARTO_BIN=$("$ROOT/scripts/check-quarto.sh")
export QUARTO_BIN
exec python3 -B scripts/build.py "${PUBLIC_OUTPUT_DIR:-$ROOT/docs}"
