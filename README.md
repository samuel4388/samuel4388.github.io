# 사무엘의 수리 언어 블로그

[사무엘의 수리 언어 블로그](https://samuel4388.github.io/)를 만드는 Quarto 프로젝트입니다. GitHub Pages는 main의 docs를 사용합니다.

## 공개 원고와 목록

- 홈은 최근 글 다섯 편을 보여 줍니다. list.html에서 전체 글과 태그를 볼 수 있습니다. 소개 본문은 about.qmd에 있습니다.
- 사이트 이름은 index.qmd의 title에서 읽습니다. 홈 제목, 메뉴 로고, 탭 제목, 공유 메타데이터와 검색 색인에 함께 반영됩니다.
- posts 아래 각 글의 index.qmd에 제목, 최초 발행일과 세부 분류가 있습니다. 기존 링크를 유지하려면 폴더 이름을 유지하세요.
- public.json에서 공개할 원고와 첨부를 지정합니다. 기존 분야(field)는 그대로 두고 원고의 categories와 함께 태그로 표시합니다. 목록에서 여러 태그를 선택하면 모두 포함하는 글만 남습니다.
- 같은 블로그의 글은 `../글-폴더/index.html` 형태의 상대 링크로 연결하세요. 공개 목록에 있는 글로 연결하면 대상 글에도 역방향 링크가 생깁니다. 목록 밖으로 향한 링크와 표시 문구는 공개 전에 원고에서 정리하세요.
- 기존 Markdown의 줄 접기는 유지합니다. public.json의 선택 항목 `enter`는 줄바꿈으로 표시할 개행의 번호 목록(0부터 시작) 또는 모든 개행을 지정하는 `"all"`입니다. 변환은 임시 렌더링 사본에서만 수행합니다.
- 이 저장소는 공개입니다. 목록에 없는 파일도 Git에 커밋하면 공개되므로 공개 대상만 추가하세요.

## 빌드와 확인

Quarto 1.9.38과 Python 3.9 이상을 사용합니다. Quarto 경로는 QUARTO_BIN으로 지정할 수 있습니다.

먼저 저장소 최상위 폴더에서 임시 빌드를 실행합니다.

```sh
PUBLIC_OUTPUT_DIR="$PWD/.build-check" ./scripts/build-public.sh
python3 -m http.server 8000 --bind 127.0.0.1 --directory .build-check
```

[로컬 미리보기](http://127.0.0.1:8000/)에서 글 목록과 본문, 검색을 확인합니다. 서버는 Control+C로 멈춥니다. macOS에서는 임시 빌드 후 `open .build-check/index.html`로도 열 수 있습니다.

빌드 명령은 명시된 입력만 임시 폴더에 복사하고 코드 실행을 끈 채 Quarto로 본문과 MathML을 만듭니다. 이어서 탐색 메뉴와 검색 색인을 만들고 출력 파일, 발행일, 분야, 한글 경로, 링크, 수식과 이미지를 검사합니다. 이전 글의 원본은 변경하지 않습니다. 단독 quarto render는 최종 사이트 구성 단계를 수행하지 않습니다.

공개용 결과를 검토한 뒤 docs를 갱신하고 차이를 확인합니다.

```sh
./scripts/build-public.sh
python3 scripts/check-rendered-site.py --site docs --project .
git status --short
git diff --stat
```

검토 후 docs에 빌드할 때 이전 디자인의 green.svg와 landscape.svg는 원본과 동일한 경우에만 출력에서 제거합니다. 그 밖에 새 결과에 없는 파일이 있으면 덮어쓰기를 멈춥니다. 이 경우 빈 임시 폴더에서 먼저 결과를 확인하세요. main에 반영한 뒤에는 Pages 배포 커밋과 실제 공개 파일도 확인하세요.

## 배포 확인

`site-version.json`은 자신을 제외한 정적 파일들의 상대 경로와 SHA-256을 정렬해 계산한 공개판 식별값입니다. 빌드 시각이나 로컬 경로는 기록하지 않습니다. 배포 후에는 이 값과 각 파일의 실제 응답, 철회한 페이지와 첨부의 접근 여부를 함께 확인합니다. 같은 내용을 다시 만들면 같은 값이 나옵니다.
