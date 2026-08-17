#!/bin/sh
set -eu

EXPECTED_VERSION=1.9.38
QUARTO_BIN=${QUARTO_BIN:-"$HOME/.local/share/quarto/$EXPECTED_VERSION/bin/quarto"}

if [ ! -x "$QUARTO_BIN" ]; then
  echo "오류: Quarto $EXPECTED_VERSION 실행 파일을 찾을 수 없습니다." >&2
  echo "예상 위치: $QUARTO_BIN" >&2
  exit 1
fi

ACTUAL_VERSION=$("$QUARTO_BIN" --version)
if [ "$ACTUAL_VERSION" != "$EXPECTED_VERSION" ]; then
  echo "오류: Quarto $EXPECTED_VERSION이 필요하지만 $ACTUAL_VERSION이 확인되었습니다." >&2
  exit 1
fi

printf '%s\n' "$QUARTO_BIN"
