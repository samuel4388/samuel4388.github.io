from __future__ import annotations

import argparse
import hashlib
import re
import unicodedata
from pathlib import Path
from typing import Any, Iterable

import yaml


TEXT_SUFFIXES = {
    ".css", ".csv", ".htm", ".html", ".js", ".json", ".md", ".qmd",
    ".svg", ".txt", ".xml", ".yaml", ".yml",
}
LOCAL_MARKERS = ("/api/", "127.0.0.1:8000", "localhost:8000")
PRIVATE_FILENAMES = {"plan.yaml", ".local-plan.env"}
PLAN_LINK = re.compile(r"href\s*=\s*['\"]([^'\"]+)['\"]", re.IGNORECASE)


def iter_values(value: Any) -> Iterable[str]:
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for nested in value.values():
            yield from iter_values(nested)
    elif isinstance(value, list):
        for nested in value:
            yield from iter_values(nested)


def private_markers(plan: dict[str, Any]) -> set[str]:
    markers: set[str] = set()
    for project in plan.get("projects", []):
        for key in ("id", "name", "summary", "next_action", "target", "milestones"):
            for value in iter_values(project.get(key)):
                value = value.strip()
                if len(value) >= 6 and not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
                    markers.add(value)
    return markers


def normalized_forms(value: str) -> tuple[str, str]:
    return unicodedata.normalize("NFC", value), unicodedata.normalize("NFD", value)


def main() -> int:
    parser = argparse.ArgumentParser(description="공개 Quarto 산출물의 일정 데이터 누출 검사")
    parser.add_argument("--site", type=Path, required=True)
    parser.add_argument("--data", type=Path, required=True)
    args = parser.parse_args()

    site = args.site.resolve(strict=True)
    data_path = args.data.resolve(strict=True)
    plan_bytes = data_path.read_bytes()
    plan = yaml.safe_load(plan_bytes)
    markers = private_markers(plan)
    plan_digest = hashlib.sha256(plan_bytes).digest()
    failures: set[str] = set()

    if (site / "plan").exists():
        failures.add("docs/plan/ 또는 동명 항목이 존재합니다")

    for path in site.rglob("*"):
        if not path.is_file():
            continue
        relative = path.relative_to(site)
        lowered_parts = {part.lower() for part in relative.parts}
        if "local_plan" in lowered_parts or "local_plan" in path.name.lower():
            failures.add("로컬 전용 local_plan 자원이 포함되었습니다")
        if path.name.lower() in PRIVATE_FILENAMES:
            failures.add("private 일정 설정 또는 데이터 파일이 포함되었습니다")

        content = path.read_bytes()
        if hashlib.sha256(content).digest() == plan_digest:
            failures.add("실제 plan.yaml과 동일한 파일이 포함되었습니다")
        if path.suffix.lower() not in TEXT_SUFFIXES:
            continue
        text = content.decode("utf-8", errors="ignore")
        if any(marker in text for marker in LOCAL_MARKERS):
            failures.add("로컬 API 또는 localhost 설정이 포함되었습니다")
        if path.suffix.lower() in {".html", ".htm"}:
            for href in PLAN_LINK.findall(text):
                clean = href.split("?", 1)[0].split("#", 1)[0]
                if clean == "plan" or clean.startswith("plan/") or "/plan/" in clean or clean.endswith("/plan"):
                    failures.add("공개 HTML에 일정 링크가 포함되었습니다")
                    break
        normalized_text = normalized_forms(text)
        if any(any(form and form in candidate for candidate in normalized_text) for marker in markers for form in normalized_forms(marker)):
            failures.add("실제 일정 데이터의 private 식별자가 포함되었습니다")

    if failures:
        print("공개 산출물 privacy 검사: 실패")
        for failure in sorted(failures):
            print(f"- {failure}")
        return 1

    print("공개 산출물 privacy 검사: 통과")
    print("일정 경로, API, 데이터 파일, 로컬 자원 및 private 식별자 누출이 없습니다.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
