# 사무엘의 서재

[사무엘의 수리 언어 블로그](https://samuel4388.github.io/)를 만드는 Quarto 프로젝트입니다. GitHub Pages는 main의 docs를 사용합니다.

## 공개 원고와 목록

- index.qmd와 about.qmd는 홈과 소개의 본문입니다.
- posts 아래 각 글의 index.qmd에 제목, 최초 발행일과 세부 분류가 있습니다. 기존 링크를 유지하려면 폴더 이름을 유지하세요.
- public.json에서 공개할 원고, 분야와 이미지를 지정합니다. 분야는 수학, 언어, 생각 중 하나입니다. 기존 세부 분류는 검색과 관련 글에 함께 사용합니다.
- assets에 서재 디자인과 검색 기능이 있습니다. scripts/shelf.py가 한국어 페이지를 구성합니다.
- 이 저장소는 공개입니다. 목록에 없는 파일도 Git에 커밋하면 공개되므로 공개 대상만 추가하세요.

## 빌드와 확인

Quarto 1.9.38과 Python 3.9 이상을 사용합니다. Quarto 경로는 QUARTO_BIN으로 지정할 수 있습니다.

먼저 저장소 최상위 폴더에서 임시 빌드를 실행합니다.

```sh
PUBLIC_OUTPUT_DIR="$PWD/.build-check" ./scripts/build-public.sh
python3 -m http.server 8000 --bind 127.0.0.1 --directory .build-check
```

[로컬 미리보기](http://127.0.0.1:8000/)에서 글 목록과 본문, 검색을 확인합니다. 서버는 Control+C로 멈춥니다.

빌드 명령은 명시된 입력만 임시 폴더에 복사하고 코드 실행을 끈 채 Quarto로 본문과 MathML을 만듭니다. 이어서 탐색 메뉴와 검색 색인을 만들고 출력 파일, 발행일, 분야, 한글 경로, 링크, 수식과 이미지를 검사합니다. 이전 글의 원본은 변경하지 않습니다. 단독 quarto render는 최종 사이트 구성 단계를 수행하지 않습니다.

공개용 결과를 검토한 뒤 docs를 갱신하고 차이를 확인합니다.

```sh
./scripts/build-public.sh
python3 scripts/check-rendered-site.py --site docs --project .
git status --short
git diff --stat
```

기존 출력 폴더에 새 결과에 없는 파일이 있으면 덮어쓰기를 멈춥니다. 이 경우 빈 임시 폴더에서 먼저 결과를 확인하세요. main에 반영한 뒤에는 Pages 배포 커밋과 실제 공개 파일도 확인하세요.
