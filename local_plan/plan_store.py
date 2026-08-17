from __future__ import annotations

import copy
import os
import re
import shutil
import tempfile
import threading
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict

import yaml


ID_PATTERN = re.compile(r"^[a-z0-9][a-z0-9-]{1,63}$")
TARGET_KINDS = {"date", "range", "text"}
MILESTONE_STATUSES = {"planned", "completed"}
DEFAULT_BACKUP_KEEP = 100


class PlanValidationError(ValueError):
    pass


def _require_text(value: Any, label: str, *, optional: bool = False) -> str:
    if value is None and optional:
        return ""
    if not isinstance(value, str):
        raise PlanValidationError(f"{label}은(는) 문자열이어야 합니다.")
    value = value.strip()
    if not value and not optional:
        raise PlanValidationError(f"{label}은(는) 비워 둘 수 없습니다.")
    return value


def _validate_id(value: Any, label: str) -> str:
    value = _require_text(value, label)
    if not ID_PATTERN.fullmatch(value):
        raise PlanValidationError(f"{label} 형식이 올바르지 않습니다: {value}")
    return value


def _validate_iso_date(value: Any, label: str) -> str:
    value = _require_text(value, label)
    try:
        datetime.strptime(value, "%Y-%m-%d")
    except ValueError as exc:
        raise PlanValidationError(f"{label}은 YYYY-MM-DD 형식이어야 합니다.") from exc
    return value


def validate_plan(plan: Any) -> Dict[str, Any]:
    if not isinstance(plan, dict):
        raise PlanValidationError("YAML 최상위 값은 객체여야 합니다.")
    if plan.get("schema_version") != 1:
        raise PlanValidationError("지원하는 schema_version은 1입니다.")

    meta = plan.get("meta")
    if not isinstance(meta, dict):
        raise PlanValidationError("meta가 필요합니다.")
    _require_text(meta.get("title"), "meta.title")

    settings = plan.get("settings")
    if not isinstance(settings, dict):
        raise PlanValidationError("settings가 필요합니다.")
    status_ids = _validate_options(settings.get("statuses"), "statuses")
    priority_ids = _validate_options(settings.get("priorities"), "priorities")

    areas = plan.get("areas")
    projects = plan.get("projects")
    if not isinstance(areas, list) or not isinstance(projects, list):
        raise PlanValidationError("areas와 projects는 목록이어야 합니다.")

    area_ids = set()
    for area in areas:
        if not isinstance(area, dict):
            raise PlanValidationError("각 area는 객체여야 합니다.")
        area_id = _validate_id(area.get("id"), "area.id")
        if area_id in area_ids:
            raise PlanValidationError(f"중복 area ID: {area_id}")
        area_ids.add(area_id)
        _require_text(area.get("name"), f"area({area_id}).name")
        _require_text(area.get("description"), f"area({area_id}).description", optional=True)

    project_ids = set()
    for project in projects:
        if not isinstance(project, dict):
            raise PlanValidationError("각 project는 객체여야 합니다.")
        project_id = _validate_id(project.get("id"), "project.id")
        if project_id in project_ids:
            raise PlanValidationError(f"중복 project ID: {project_id}")
        project_ids.add(project_id)
        _require_text(project.get("name"), f"project({project_id}).name")
        if project.get("area_id") not in area_ids:
            raise PlanValidationError(f"존재하지 않는 area_id: {project.get('area_id')}")
        if project.get("status") not in status_ids:
            raise PlanValidationError(f"지원하지 않는 status: {project.get('status')}")
        if project.get("priority") not in priority_ids:
            raise PlanValidationError(f"지원하지 않는 priority: {project.get('priority')}")
        _require_text(project.get("summary"), f"project({project_id}).summary", optional=True)
        _require_text(project.get("next_action"), f"project({project_id}).next_action", optional=True)
        _validate_target(project.get("target"), project_id)
        _validate_milestones(project.get("milestones", []), project_id)
        if not isinstance(project.get("dependencies", []), list):
            raise PlanValidationError(f"project({project_id}).dependencies는 목록이어야 합니다.")

    for project in projects:
        project_id = project["id"]
        for dependency in project.get("dependencies", []):
            if dependency not in project_ids:
                raise PlanValidationError(f"{project_id}의 의존 항목을 찾을 수 없습니다: {dependency}")
            if dependency == project_id:
                raise PlanValidationError(f"{project_id}는 자기 자신에 의존할 수 없습니다.")
    return plan


def _validate_options(options: Any, label: str) -> set:
    if not isinstance(options, list) or not options:
        raise PlanValidationError(f"settings.{label}는 비어 있지 않은 목록이어야 합니다.")
    ids = set()
    for option in options:
        if not isinstance(option, dict):
            raise PlanValidationError(f"settings.{label}의 각 값은 객체여야 합니다.")
        option_id = _validate_id(option.get("id"), f"settings.{label}.id")
        _require_text(option.get("label"), f"settings.{label}.label")
        if option_id in ids:
            raise PlanValidationError(f"settings.{label}에 중복 ID가 있습니다: {option_id}")
        ids.add(option_id)
    return ids


def _validate_target(target: Any, project_id: str) -> None:
    if target is None:
        return
    if not isinstance(target, dict):
        raise PlanValidationError(f"project({project_id}).target은 객체여야 합니다.")
    kind = target.get("kind")
    if kind not in TARGET_KINDS:
        raise PlanValidationError(f"project({project_id}).target.kind가 올바르지 않습니다.")
    if kind == "date":
        _validate_iso_date(target.get("date"), f"project({project_id}).target.date")
    elif kind == "range":
        start = _validate_iso_date(target.get("start"), f"project({project_id}).target.start")
        end = _validate_iso_date(target.get("end"), f"project({project_id}).target.end")
        if start > end:
            raise PlanValidationError(f"project({project_id})의 기간 시작일이 종료일보다 늦습니다.")
    if kind == "text":
        _require_text(target.get("label"), f"project({project_id}).target.label")
    else:
        _require_text(target.get("label"), f"project({project_id}).target.label", optional=True)


def _validate_milestones(milestones: Any, project_id: str) -> None:
    if not isinstance(milestones, list):
        raise PlanValidationError(f"project({project_id}).milestones는 목록이어야 합니다.")
    ids = set()
    for milestone in milestones:
        if not isinstance(milestone, dict):
            raise PlanValidationError(f"project({project_id})의 milestone은 객체여야 합니다.")
        milestone_id = _validate_id(milestone.get("id"), "milestone.id")
        if milestone_id in ids:
            raise PlanValidationError(f"project({project_id})에 중복 milestone ID가 있습니다.")
        ids.add(milestone_id)
        _require_text(milestone.get("name"), f"milestone({milestone_id}).name")
        if milestone.get("date"):
            _validate_iso_date(milestone["date"], f"milestone({milestone_id}).date")
        if milestone.get("status", "planned") not in MILESTONE_STATUSES:
            raise PlanValidationError(f"milestone({milestone_id}).status가 올바르지 않습니다.")


class PlanStore:
    def __init__(
        self,
        path: Path,
        *,
        backup_dir: Path | None = None,
        backup_keep: int = DEFAULT_BACKUP_KEEP,
    ):
        self.path = Path(path)
        if backup_keep < 1:
            raise ValueError("backup_keep은 1 이상이어야 합니다.")
        if backup_dir is None:
            data_parent = self.path.parent
            backup_dir = (
                data_parent.parent / "backups"
                if data_parent.name == "data"
                else data_parent / "backups"
            )
        self.backup_dir = Path(backup_dir)
        self.backup_keep = backup_keep
        self._lock = threading.RLock()

    def load(self) -> Dict[str, Any]:
        with self._lock:
            try:
                with self.path.open("r", encoding="utf-8") as stream:
                    plan = yaml.safe_load(stream)
            except FileNotFoundError as exc:
                raise PlanValidationError(f"계획 파일을 찾을 수 없습니다: {self.path}") from exc
            except yaml.YAMLError as exc:
                raise PlanValidationError(f"YAML을 읽을 수 없습니다: {exc}") from exc
            validate_plan(plan)
            return copy.deepcopy(plan)

    def add_project(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        with self._lock:
            plan = self.load()
            project = self._normalize_project(payload)
            project["id"] = project.get("id") or f"project-{uuid.uuid4().hex[:10]}"
            if any(item["id"] == project["id"] for item in plan["projects"]):
                raise PlanValidationError(f"이미 사용 중인 ID입니다: {project['id']}")
            plan["projects"].append(project)
            self._save(plan)
            return copy.deepcopy(project)

    def update_project(self, project_id: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        with self._lock:
            plan = self.load()
            index = next((i for i, item in enumerate(plan["projects"]) if item["id"] == project_id), None)
            if index is None:
                raise KeyError(project_id)
            project = self._normalize_project(payload)
            project["id"] = project_id
            plan["projects"][index] = project
            self._save(plan)
            return copy.deepcopy(project)

    def delete_project(self, project_id: str) -> None:
        with self._lock:
            plan = self.load()
            if not any(item["id"] == project_id for item in plan["projects"]):
                raise KeyError(project_id)
            dependants = [item["name"] for item in plan["projects"] if project_id in item.get("dependencies", [])]
            if dependants:
                raise PlanValidationError("다른 항목이 이 계획에 의존합니다: " + ", ".join(dependants))
            plan["projects"] = [item for item in plan["projects"] if item["id"] != project_id]
            self._save(plan)

    def _normalize_project(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        if not isinstance(payload, dict):
            raise PlanValidationError("계획 항목은 객체여야 합니다.")
        allowed = {
            "id", "name", "area_id", "status", "priority", "summary",
            "target", "next_action", "milestones", "dependencies",
        }
        project = {key: copy.deepcopy(value) for key, value in payload.items() if key in allowed}
        project.setdefault("summary", "")
        project.setdefault("next_action", "")
        project.setdefault("milestones", [])
        project.setdefault("dependencies", [])
        if not project.get("target"):
            project.pop("target", None)
        for milestone in project["milestones"]:
            if isinstance(milestone, dict):
                milestone.setdefault("id", f"milestone-{uuid.uuid4().hex[:10]}")
                milestone.setdefault("status", "planned")
        return project

    def _save(self, plan: Dict[str, Any]) -> None:
        plan["meta"]["updated_at"] = datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")
        validate_plan(plan)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._backup_current()
        fd, temp_name = tempfile.mkstemp(prefix=f".{self.path.name}.", suffix=".tmp", dir=str(self.path.parent))
        try:
            with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as stream:
                yaml.safe_dump(plan, stream, allow_unicode=True, sort_keys=False, width=100)
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temp_name, self.path)
            try:
                directory_fd = os.open(str(self.path.parent), os.O_RDONLY)
                try:
                    os.fsync(directory_fd)
                finally:
                    os.close(directory_fd)
            except OSError:
                pass
        finally:
            if os.path.exists(temp_name):
                os.unlink(temp_name)

    def _backup_current(self) -> None:
        if not self.path.is_file():
            return

        temp_name = None
        try:
            self.backup_dir.mkdir(parents=True, exist_ok=True)
            timestamp = datetime.now().astimezone().strftime("%Y-%m-%d-%H%M%S-%f")
            backup_path = self.backup_dir / f"plan-{timestamp}.yaml"
            fd, temp_name = tempfile.mkstemp(
                prefix=".plan-backup-", suffix=".tmp", dir=str(self.backup_dir),
            )
            with self.path.open("rb") as source, os.fdopen(fd, "wb") as destination:
                shutil.copyfileobj(source, destination)
                destination.flush()
                os.fsync(destination.fileno())
            os.replace(temp_name, backup_path)
            temp_name = None

            backups = sorted(
                self.backup_dir.glob("plan-*.yaml"),
                key=lambda item: (item.stat().st_mtime_ns, item.name),
                reverse=True,
            )
            for expired in backups[self.backup_keep:]:
                expired.unlink()
        except OSError as exc:
            raise PlanValidationError(
                "일정 백업을 만들 수 없어 원본 파일을 저장하지 않았습니다."
            ) from exc
        finally:
            if temp_name and os.path.exists(temp_name):
                os.unlink(temp_name)
