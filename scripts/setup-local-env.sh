#!/bin/sh
set -eu

PROJECT_ROOT=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
VENV_DIR="$PROJECT_ROOT/.venv"

if [ ! -x "$VENV_DIR/bin/python" ]; then
  echo "로컬 실행 환경을 준비합니다..."
  python3 -m venv "$VENV_DIR"
fi

if ! "$VENV_DIR/bin/python" -c 'import yaml' >/dev/null 2>&1; then
  "$VENV_DIR/bin/python" -m pip install \
    --disable-pip-version-check --no-cache-dir \
    -r "$PROJECT_ROOT/requirements-local.txt"
fi

