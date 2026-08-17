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


if __name__ == "__main__":
    unittest.main()

