#!/bin/sh
set -eu

PROJECT_ROOT=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
PORT=8000
BASE_URL="http://127.0.0.1:$PORT"
NO_BROWSER=0

if [ "${1:-}" = "--no-browser" ]; then
  NO_BROWSER=1
elif [ "$#" -gt 0 ]; then
  echo "사용법: ./start-local.command [--no-browser]" >&2
  exit 2
fi

cd "$PROJECT_ROOT"

if python3 -c 'import json, sys, urllib.request; response=json.load(urllib.request.urlopen(sys.argv[1], timeout=1)); raise SystemExit(0 if response.get("service") == "myblog-local-plan" else 1)' "$BASE_URL/api/health" >/dev/null 2>&1; then
  echo "기존 로컬 블로그 서버가 실행 중입니다: $BASE_URL/"
  if [ "$NO_BROWSER" -eq 0 ]; then
    open "$BASE_URL/"
  fi
  exit 0
fi

if lsof -nP -iTCP:"$PORT" -sTCP:LISTEN >/dev/null 2>&1; then
  echo "오류: 127.0.0.1:$PORT 포트가 다른 프로그램에서 사용 중입니다." >&2
  echo "해당 프로그램을 정상 종료한 뒤 다시 실행해 주세요. 다른 프로세스를 자동으로 종료하지 않았습니다." >&2
  exit 1
fi

"$PROJECT_ROOT/scripts/check-quarto.sh" >/dev/null
PLAN_PATH=$("$PROJECT_ROOT/scripts/resolve-plan-path.sh")
"$PROJECT_ROOT/scripts/build-local.sh"

"$PROJECT_ROOT/.venv/bin/python" -m local_plan.server \
  --data "$PLAN_PATH" \
  --site "$PROJECT_ROOT/.local-build" \
  --port "$PORT" &
SERVER_PID=$!

cleanup() {
  if kill -0 "$SERVER_PID" >/dev/null 2>&1; then
    kill "$SERVER_PID" >/dev/null 2>&1 || true
    wait "$SERVER_PID" >/dev/null 2>&1 || true
  fi
}
trap cleanup INT TERM EXIT

READY=0
ATTEMPT=0
while [ "$ATTEMPT" -lt 50 ]; do
  if ! kill -0 "$SERVER_PID" >/dev/null 2>&1; then
    echo "오류: 로컬 서버가 준비되기 전에 종료되었습니다." >&2
    wait "$SERVER_PID"
  fi
  if "$PROJECT_ROOT/.venv/bin/python" -c 'import json, sys, urllib.request; response=json.load(urllib.request.urlopen(sys.argv[1], timeout=1)); raise SystemExit(0 if response.get("service") == "myblog-local-plan" else 1)' "$BASE_URL/api/health" >/dev/null 2>&1; then
    READY=1
    break
  fi
  ATTEMPT=$((ATTEMPT + 1))
  sleep 0.1
done

if [ "$READY" -ne 1 ]; then
  echo "오류: 로컬 서버의 준비 상태를 확인하지 못했습니다." >&2
  exit 1
fi

echo "로컬 블로그가 준비되었습니다: $BASE_URL/"
if [ "$NO_BROWSER" -eq 0 ]; then
  open "$BASE_URL/"
fi
echo "종료하려면 이 창에서 Control-C를 누르세요."
wait "$SERVER_PID"
