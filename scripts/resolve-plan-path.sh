#!/bin/sh
set -eu

PROJECT_ROOT=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
LOCAL_CONFIG="$PROJECT_ROOT/.local-plan.env"

if [ -z "${PLAN_DATA_PATH:-}" ] && [ -f "$LOCAL_CONFIG" ]; then
  # This file is local-only and excluded by the repository .gitignore.
  . "$LOCAL_CONFIG"
fi

if [ -z "${PLAN_DATA_PATH:-}" ]; then
  echo "오류: 일정 데이터 경로가 설정되지 않았습니다." >&2
  echo ".local-plan.env에 PLAN_DATA_PATH를 지정하거나 환경변수를 설정해 주세요." >&2
  exit 1
fi

CANDIDATE=$PLAN_DATA_PATH

if [ ! -f "$CANDIDATE" ]; then
  echo "오류: 일정 데이터 파일을 찾을 수 없습니다." >&2
  echo "PLAN_DATA_PATH를 올바른 plan.yaml 경로로 지정하거나 기본 위치를 확인해 주세요." >&2
  exit 1
fi

python3 -c 'from pathlib import Path; import sys; print(Path(sys.argv[1]).expanduser().resolve(strict=True))' "$CANDIDATE"
