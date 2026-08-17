import copy
import tempfile
import unittest
from pathlib import Path

import yaml

from local_plan.plan_store import PlanStore, PlanValidationError


def sample_plan():
    return {
        "schema_version": 1,
        "meta": {"title": "Test plan", "updated_at": "2026-01-01T00:00:00+09:00"},
        "settings": {
            "statuses": [{"id": "planned", "label": "Planned"}, {"id": "active", "label": "Active"}],
            "priorities": [{"id": "low", "label": "Low"}],
        },
        "areas": [{"id": "research", "name": "Research", "description": ""}],
        "projects": [],
    }


class PlanStoreTest(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.path = Path(self.temp_dir.name) / "plan.yaml"
        self.path.write_text(yaml.safe_dump(sample_plan(), sort_keys=False), encoding="utf-8")
        self.store = PlanStore(self.path)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_add_update_delete_persists(self):
        project = self.store.add_project({
            "name": "Temporary test", "area_id": "research", "status": "planned",
            "priority": "low", "summary": "Temporary", "next_action": "Check",
            "target": {"kind": "date", "date": "2027-01-10"},
            "milestones": [{"name": "First step", "date": "2026-12-01"}],
            "dependencies": [],
        })
        reloaded = PlanStore(self.path).load()
        self.assertTrue(any(item["id"] == project["id"] for item in reloaded["projects"]))

        changed = copy.deepcopy(project)
        changed["status"] = "active"
        self.store.update_project(project["id"], changed)
        current = next(item for item in self.store.load()["projects"] if item["id"] == project["id"])
        self.assertEqual(current["status"], "active")

        self.store.delete_project(project["id"])
        self.assertFalse(any(item["id"] == project["id"] for item in self.store.load()["projects"]))
        yaml.safe_load(self.path.read_text(encoding="utf-8"))

    def test_invalid_write_does_not_replace_file(self):
        before = self.path.read_bytes()
        with self.assertRaises(PlanValidationError):
            self.store.add_project({
                "name": "Invalid", "area_id": "research", "status": "planned",
                "priority": "low", "target": {
                    "kind": "range", "start": "2027-03-01", "end": "2027-01-01",
                },
            })
        self.assertEqual(before, self.path.read_bytes())

    def test_backup_contains_previous_version(self):
        before = self.path.read_bytes()
        self.store.add_project({
            "name": "Backup test", "area_id": "research", "status": "planned",
            "priority": "low", "summary": "", "next_action": "",
            "milestones": [], "dependencies": [],
        })

        backups = list((self.path.parent / "backups").glob("plan-*.yaml"))
        self.assertEqual(len(backups), 1)
        self.assertEqual(backups[0].read_bytes(), before)

    def test_backup_failure_prevents_write(self):
        blocked_backup_dir = self.path.parent / "not-a-directory"
        blocked_backup_dir.write_text("blocked", encoding="utf-8")
        store = PlanStore(self.path, backup_dir=blocked_backup_dir)
        before = self.path.read_bytes()

        with self.assertRaisesRegex(PlanValidationError, "백업"):
            store.add_project({
                "name": "Must not be saved", "area_id": "research", "status": "planned",
                "priority": "low", "summary": "", "next_action": "",
                "milestones": [], "dependencies": [],
            })
        self.assertEqual(self.path.read_bytes(), before)

    def test_backup_retention_keeps_latest_versions(self):
        store = PlanStore(self.path, backup_keep=2)
        project = store.add_project({
            "name": "Retention test", "area_id": "research", "status": "planned",
            "priority": "low", "summary": "", "next_action": "",
            "milestones": [], "dependencies": [],
        })
        project["summary"] = "first update"
        store.update_project(project["id"], project)
        project["summary"] = "second update"
        store.update_project(project["id"], project)

        backups = list((self.path.parent / "backups").glob("plan-*.yaml"))
        self.assertEqual(len(backups), 2)


if __name__ == "__main__":
    unittest.main()
