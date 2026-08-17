from __future__ import annotations

import argparse
import unicodedata
from pathlib import Path


TEXT_SUFFIXES = {
    ".css", ".csv", ".htm", ".html", ".js", ".json", ".svg", ".txt", ".xml",
}


def main() -> int:
    parser = argparse.ArgumentParser(description="Quarto 산출물의 한글 URL 문자열을 NFC로 정규화")
    parser.add_argument("site", type=Path)
    args = parser.parse_args()
    site = args.site.resolve(strict=True)
    changed = 0

    for path in site.rglob("*"):
        if not path.is_file() or path.suffix.lower() not in TEXT_SUFFIXES:
            continue
        content = path.read_text(encoding="utf-8")
        normalized = unicodedata.normalize("NFC", content)
        if normalized != content:
            with path.open("w", encoding="utf-8", newline="\n") as stream:
                stream.write(normalized)
            changed += 1

    print(f"Unicode NFC 정규화 완료: {changed}개 텍스트 파일")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
