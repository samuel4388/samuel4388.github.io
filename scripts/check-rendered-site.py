from __future__ import annotations

import argparse
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit


class LinkParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.urls: list[tuple[str, str]] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        values = dict(attrs)
        if tag == "a" and values.get("href"):
            self.urls.append(("link", values["href"]))
        if tag in {"img", "script"} and values.get("src"):
            self.urls.append(("resource", values["src"]))
        if tag == "link" and values.get("href"):
            self.urls.append(("resource", values["href"]))


def expected_documents(project_root: Path) -> list[Path]:
    documents = []
    for source in project_root.rglob("*.qmd"):
        relative = source.relative_to(project_root)
        if any(part.startswith(".") for part in relative.parts):
            continue
        documents.append(relative.with_suffix(".html"))
    return sorted(documents)


def resolves(site: Path, page: Path, url: str, allow_local_plan: bool) -> bool:
    parsed = urlsplit(url)
    if parsed.scheme or parsed.netloc or not parsed.path:
        return True
    path = unquote(parsed.path)
    candidate = site / path.lstrip("/") if path.startswith("/") else page.parent / path
    try:
        relative = candidate.resolve().relative_to(site.resolve())
    except ValueError:
        return False
    if allow_local_plan and relative.parts and relative.parts[0] in {"plan", "api"}:
        return True
    possibilities = [candidate]
    if path.endswith("/"):
        possibilities.append(candidate / "index.html")
        possibilities.append(candidate.parent / f"{candidate.name}.html")
    elif not candidate.suffix:
        possibilities.extend((candidate / "index.html", candidate.with_suffix(".html")))
    return any(item.is_file() for item in possibilities)


def main() -> int:
    parser = argparse.ArgumentParser(description="Quarto 문서와 내부 링크/자원 검사")
    parser.add_argument("--site", type=Path, required=True)
    parser.add_argument("--project", type=Path, required=True)
    parser.add_argument("--allow-local-plan", action="store_true")
    args = parser.parse_args()

    site = args.site.resolve(strict=True)
    project = args.project.resolve(strict=True)
    expected = expected_documents(project)
    missing_documents = [path for path in expected if not (site / path).is_file()]
    broken: list[tuple[Path, str]] = []
    checked = 0

    for page in site.rglob("*.html"):
        parser_instance = LinkParser()
        parser_instance.feed(page.read_text(encoding="utf-8"))
        for _kind, url in parser_instance.urls:
            checked += 1
            if not resolves(site, page, url, args.allow_local_plan):
                broken.append((page.relative_to(site), url))

    if missing_documents or broken:
        print("렌더 결과 검사: 실패")
        if missing_documents:
            print(f"- 누락 문서: {len(missing_documents)}개")
        if broken:
            print(f"- 깨진 내부 링크/자원: {len(broken)}개")
            for page, _url in broken[:10]:
                print(f"  - 위치: {page}")
        return 1

    print(f"렌더 결과 검사: 통과 (문서 {len(expected)}개, 내부 링크/자원 {checked}개)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

