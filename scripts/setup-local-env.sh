#!/bin/sh
set -eu

PROJECT_ROOT=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
VENV_DIR="$PROJECT_ROOT/.venv"
EXPECTED_PYTHON=3.13
EXPECTED_PYYAML=6.0.3

if [ -n "${PYTHON_BIN:-}" ]; then
  PYTHON=$PYTHON_BIN
elif [ -x /opt/homebrew/bin/python3.13 ]; then
  PYTHON=/opt/homebrew/bin/python3.13
elif [ -x /usr/local/bin/python3.13 ]; then
  PYTHON=/usr/local/bin/python3.13
elif command -v python3.13 >/dev/null 2>&1; then
  PYTHON=$(command -v python3.13)
else
  echo "오류: Python ${EXPECTED_PYTHON}을 찾을 수 없습니다." >&2
  echo "Python ${EXPECTED_PYTHON} 안정판을 설치하거나 PYTHON_BIN을 지정해 주세요." >&2
  exit 1
fi

ACTUAL_PYTHON=$(
  "$PYTHON" -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}")'
)
if [ "$ACTUAL_PYTHON" != "$EXPECTED_PYTHON" ]; then
  echo "오류: Python ${EXPECTED_PYTHON}이 필요하지만 ${ACTUAL_PYTHON}이 확인되었습니다." >&2
  exit 1
fi

RECREATE=0
if [ -x "$VENV_DIR/bin/python" ]; then
  VENV_PYTHON=$(
    "$VENV_DIR/bin/python" -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}")'
  )
  if [ "$VENV_PYTHON" != "$EXPECTED_PYTHON" ]; then
    RECREATE=1
  fi
fi

if [ "$RECREATE" -eq 1 ]; then
  echo "Python ${EXPECTED_PYTHON}으로 로컬 실행 환경을 다시 준비합니다..."
  "$PYTHON" -m venv --clear "$VENV_DIR"
elif [ ! -x "$VENV_DIR/bin/python" ]; then
  echo "로컬 실행 환경을 준비합니다..."
  "$PYTHON" -m venv "$VENV_DIR"
fi

if ! "$VENV_DIR/bin/python" -c \
  "import yaml; raise SystemExit(yaml.__version__ != '$EXPECTED_PYYAML')" \
  >/dev/null 2>&1; then
  "$VENV_DIR/bin/python" -m pip install \
    --disable-pip-version-check --no-cache-dir \
    -r "$PROJECT_ROOT/requirements-local.txt"
fi
