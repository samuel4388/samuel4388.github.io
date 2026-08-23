# 사무엘의 수리 언어 블로그

Quarto로 만드는 공개 블로그입니다.

## 구조

```text
_quarto.yml                 블로그 설정
posts/                      글과 이미지
docs/                       GitHub Pages 공개 산출물
scripts/                    빌드와 렌더 검사 도구
```

## 준비

Quarto 1.9.38과 Python 3이 필요합니다. 기본 Quarto 위치는 `~/.local/share/quarto/1.9.38/bin/quarto`이며, 다른 위치라면 `QUARTO_BIN` 환경변수로 지정할 수 있습니다.

## 공개 빌드와 GitHub Pages

GitHub Pages는 `main` 브랜치의 `docs/`를 사용합니다. 공개 산출물을 갱신하려면 다음을 실행합니다.

```sh
./scripts/build-public.sh
```

이 명령은 렌더 후 한글 URL을 정규화하고 문서와 내부 링크를 검사합니다. `docs/` 변경은 commit 전에 반드시 검토합니다. 공개 파일을 바꾸지 않고 시험하려면 별도 출력 위치를 지정합니다.

```sh
PUBLIC_OUTPUT_DIR="$PWD/.build-check" ./scripts/build-public.sh
```

수동 검사는 다음과 같이 다시 실행할 수 있습니다.

```sh
python3 scripts/check-rendered-site.py --site docs --project .
```

## 도구 업데이트

Quarto를 바꿀 때는 기존 버전을 먼저 제거하지 않습니다. 새 버전으로 임시 빌드를 만들고 다음을 확인한 뒤 스크립트의 요구 버전을 변경합니다.

- 9개 포스트와 전체 11개 문서 렌더
- URL 집합, 한글 경로, 내부 링크, 이미지, MathJax, 홈 listing과 About

## 주의 사항

- 공개 빌드와 렌더 검사를 통과한 경우에만 `docs/`를 commit합니다.
