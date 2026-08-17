import copy
import json
import os
import shutil
import tempfile
import threading
import unittest
import urllib.request
from pathlib import Path

import yaml

from local_plan.plan_store import PlanStore, PlanValidationError
from local_plan.server import create_server
from tests.test_local_plan import sample_plan


ROOT = Path(__file__).resolve().parent.parent


class ServerIntegrationTest(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.data_path = Path(self.temp_dir.name) / "plan.yaml"
        source = os.environ.get("PLAN_DATA_PATH")
        if source:
            shutil.copyfile(Path(source), self.data_path)
        else:
            self.data_path.write_text(yaml.safe_dump(sample_plan(), sort_keys=False), encoding="utf-8")
        self.server = create_server(self.data_path, ROOT / ".local-build", 0)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.base_url = f"http://127.0.0.1:{self.server.server_port}"

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=2)
        self.temp_dir.cleanup()

    def request(self, path, *, method="GET", payload=None):
        body = None if payload is None else json.dumps(payload).encode("utf-8")
        request = urllib.request.Request(
            self.base_url + path,
            data=body,
            method=method,
            headers={"Content-Type": "application/json", "Origin": self.base_url},
        )
        with urllib.request.urlopen(request, timeout=3) as response:
            return response.status, json.load(response)

    def test_read_routes_and_write_cycle_on_temporary_copy(self):
        for path in ("/", "/about/", "/plan/", "/plan/app.js"):
            with urllib.request.urlopen(self.base_url + path, timeout=3) as response:
                self.assertEqual(response.status, 200)

        health_status, health = self.request("/api/health")
        self.assertEqual(health_status, 200)
        self.assertEqual(health["service"], "myblog-local-plan")
        _, loaded = self.request("/api/plan")
        plan = loaded["plan"]
        before_count = len(plan["projects"])
        payload = {
            "name": "Temporary integration check",
            "area_id": plan["areas"][0]["id"],
            "status": plan["settings"]["statuses"][0]["id"],
            "priority": plan["settings"]["priorities"][0]["id"],
            "summary": "Temporary API write test",
            "next_action": "Reload the temporary file",
            "target": {"kind": "date", "date": "2027-01-10"},
            "milestones": [{"name": "Temporary milestone", "date": "2026-12-01"}],
            "dependencies": [],
        }

        created_status, created_body = self.request("/api/projects", method="POST", payload=payload)
        self.assertEqual(created_status, 201)
        created = created_body["project"]
        self.assertEqual(len(PlanStore(self.data_path).load()["projects"]), before_count + 1)

        changed = copy.deepcopy(created)
        changed["summary"] = "Updated temporary API write test"
        updated_status, updated_body = self.request(
            f"/api/projects/{created['id']}", method="PUT", payload=changed,
        )
        self.assertEqual(updated_status, 200)
        self.assertEqual(updated_body["project"]["summary"], changed["summary"])

        deleted_status, deleted_body = self.request(f"/api/projects/{created['id']}", method="DELETE")
        self.assertEqual(deleted_status, 200)
        self.assertTrue(deleted_body["ok"])
        reloaded = PlanStore(self.data_path).load()
        self.assertEqual(len(reloaded["projects"]), before_count)
        self.assertFalse(any(item["id"] == created["id"] for item in reloaded["projects"]))
        yaml.safe_load(self.data_path.read_text(encoding="utf-8"))

    def test_invalid_data_is_rejected_before_server_starts(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=2)
        self.data_path.write_text("schema_version: 999\n", encoding="utf-8")
        with self.assertRaises(PlanValidationError):
            create_server(self.data_path, ROOT / ".local-build", 0)


if __name__ == "__main__":
    unittest.main()
