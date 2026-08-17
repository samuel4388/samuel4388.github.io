# 사무엘의 수리 언어 블로그

이 저장소는 두 가지 역할을 함께 관리합니다.

- Quarto로 만드는 공개 블로그
- Mac의 `127.0.0.1`에서만 실행하는 개인 일정 앱

블로그 콘텐츠와 일정 앱 코드는 Git으로 관리하지만, 실제 일정 데이터는 저장소 밖의 private `plan.yaml` 하나만 사용합니다. 기본 공개 빌드에는 일정 메뉴, 앱, API 또는 일정 데이터가 포함되지 않습니다.

## 구조

```text
_quarto.yml                 공개 블로그 설정
_quarto-local.yml           로컬 전용 일정 메뉴와 출력 설정
posts/                      공개 블로그 글과 이미지
docs/                       GitHub Pages 공개 산출물
local_plan/                 localhost 일정 앱, API, 검증·저장·백업 코드
scripts/                    환경 준비, 공개/로컬 빌드, privacy·링크 검사
tests/                      일정 저장소와 로컬 서버 회귀 테스트
start-local.command         Finder 원클릭 실행 파일
requirements-local.txt      로컬 앱의 최소 Python 의존성
.local-plan.env             private 데이터 경로 설정(직접 생성, Git 제외)
.local-build/               로컬 Quarto 산출물(Git 제외)
.venv/                      로컬 Python 환경(Git 제외)
```

## 처음 준비하기

필요한 도구는 Quarto 1.9.38과 Python 3.13입니다. 기본 Quarto 위치는 `~/.local/share/quarto/1.9.38/bin/quarto`이며, 다른 위치라면 `QUARTO_BIN` 환경변수로 지정할 수 있습니다. Python은 Homebrew의 `python@3.13` 또는 `PYTHON_BIN`으로 지정한 Python 3.13을 사용합니다.

저장소 루트에 Git에서 제외되는 `.local-plan.env`를 만들고 private 데이터 경로를 지정합니다.

```sh
PLAN_DATA_PATH="$HOME/path/to/private/data/plan.yaml"
```

실제 개인 경로나 일정 내용을 README 또는 Git 파일에 기록하지 않습니다.

## 로컬 사용법

Finder에서 `start-local.command`를 더블클릭합니다. 스크립트는 다음 작업을 수행합니다.

1. Quarto 1.9.38과 Python 3.13 확인
2. 필요할 때 `.venv` 생성 및 PyYAML 6.0.3 설치
3. `.local-build/`에 로컬 블로그 렌더
4. 외부 `plan.yaml` 스키마 검증
5. 블로그와 `/plan/`, `/api/`를 함께 제공하는 서버를 `127.0.0.1:8000`에 실행
6. 준비가 끝나면 기본 브라우저 열기

종료하려면 열린 터미널에서 `Control-C`를 누릅니다. 이미 같은 로컬 서버가 실행 중이면 브라우저만 열며, 8000 포트를 다른 프로그램이 사용 중이면 그 프로그램을 종료하지 않고 오류를 표시합니다.

## 일정 데이터와 백업

일정 데이터의 single source of truth는 저장소 밖의 private `plan.yaml`입니다. 앱의 추가·수정·삭제 작업은 YAML 검증 후 원자적으로 저장됩니다.

각 저장 직전에 기존 원본을 `plan.yaml`이 있는 `data/`의 형제 `backups/` 폴더에 타임스탬프 YAML로 백업합니다. 최근 100개를 보존하며, 백업 생성이나 보존 정리에 실패하면 원본 저장도 중단합니다.

실제 데이터로는 읽기 검증만 수행합니다. 자동 테스트의 쓰기 작업은 임시 복사본에서만 실행됩니다.

## 공개 빌드와 GitHub Pages

GitHub Pages는 `main` 브랜치의 `docs/`를 사용합니다. 공개 산출물을 갱신하려면 다음을 실행합니다.

```sh
./scripts/build-public.sh
```

이 명령은 렌더 후 privacy 검사를 실행하며 누출 가능성이 있으면 실패합니다. `docs/` 변경은 commit 전에 반드시 검토합니다. 공개 파일을 바꾸지 않고 시험하려면 별도 출력 위치를 지정합니다.

```sh
PUBLIC_OUTPUT_DIR="$PWD/.local-build/public-check" ./scripts/build-public.sh
```

수동 검사는 다음과 같이 다시 실행할 수 있습니다.

```sh
PLAN_PATH=$(./scripts/resolve-plan-path.sh)
./.venv/bin/python scripts/check-public-privacy.py --site docs --data "$PLAN_PATH"
./.venv/bin/python scripts/check-rendered-site.py --site docs --project .
```

## 테스트

로컬 빌드가 준비된 상태에서 다음을 실행합니다.

```sh
PLAN_DATA_PATH=$(./scripts/resolve-plan-path.sh) ./.venv/bin/python -m unittest discover -v
```

서버 테스트는 실제 데이터를 임시 디렉터리로 복사한 뒤 그 복사본만 수정합니다.

## 도구 업데이트

Quarto 또는 Python을 바꿀 때는 기존 버전을 먼저 제거하지 않습니다. 새 버전으로 공개·로컬 임시 빌드를 만들고 다음을 확인한 뒤 스크립트의 요구 버전을 변경합니다.

- 9개 포스트와 전체 11개 문서 렌더
- URL 집합, 한글 경로, 내부 링크, 이미지, MathJax, 홈 listing과 About
- 로컬 일정 화면과 API, 임시 데이터 CRUD
- 공개 privacy 검사와 실제 `plan.yaml` 작업 전후 체크섬

## 주의 사항

- 실제 `plan.yaml`과 `.local-plan.env`를 Git에 추가하지 않습니다.
- 공개 빌드는 privacy 검사를 통과한 경우에만 `docs/`를 commit합니다.
- 일정 서버는 `127.0.0.1` 전용입니다. LAN 또는 외부 주소로 bind하지 않습니다.
- 일정 쓰기 테스트에는 실제 데이터를 사용하지 않습니다.
