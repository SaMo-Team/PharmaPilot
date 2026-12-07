import tempfile
import unittest
from pathlib import Path

from pharmapilot_agent import store


class ApprovalSecurityTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.conn = store.connect(Path(self.tmp.name) / "test.db")
        self.addCleanup(self.conn.close)

        self.run_id = store.start_run(
            self.conn, "Test approval security", "cli"
        )
        self.action_id = store.propose_action(
            self.conn,
            self.run_id,
            "data_correction",
            "Test data correction",
            {"file": "sample.csv", "row": 2, "issue": "Invalid value"},
            "Test proposal",
            ["sample.csv row 2"],
        )

    def test_wrong_role_cannot_approve(self):
        with self.assertRaises(PermissionError):
            store.decide_action(
                self.conn, self.action_id, "approve", "sara", "qa_manager"
            )
        self.assertEqual(
            store.get_action(self.conn, self.action_id)["status"], "pending"
        )

    def test_wrong_role_cannot_reject(self):
        with self.assertRaises(PermissionError):
            store.decide_action(
                self.conn, self.action_id, "reject", "sara", "qa_manager"
            )
        self.assertEqual(
            store.get_action(self.conn, self.action_id)["status"], "pending"
        )

    def test_cannot_execute_before_approval(self):
        calls = []

        def executor(conn, action):
            calls.append(action["id"])
            return {"ok": True}

        result = store.execute_action(
            self.conn, self.action_id, {"data_correction": executor}
        )
        self.assertTrue(result["already_handled"])
        self.assertEqual(result["status"], "pending")
        self.assertEqual(calls, [])

    def test_approved_action_executes_only_once(self):
        store.decide_action(
            self.conn, self.action_id, "approve", "omar", "qc_supervisor"
        )

        calls = []

        def executor(conn, action):
            calls.append(action["id"])
            return {"ok": True}

        first = store.execute_action(
            self.conn, self.action_id, {"data_correction": executor}
        )
        second = store.execute_action(
            self.conn, self.action_id, {"data_correction": executor}
        )

        self.assertEqual(first["status"], "executed")
        self.assertTrue(second["already_handled"])
        self.assertEqual(len(calls), 1)

    def test_approval_is_recorded_in_audit_log(self):
        store.decide_action(
            self.conn, self.action_id, "approve", "omar", "qc_supervisor"
        )

        row = self.conn.execute(
            "SELECT actor, event, detail FROM audit_log ORDER BY id DESC LIMIT 1"
        ).fetchone()

        self.assertEqual(row["actor"], "omar")
        self.assertEqual(row["event"], "approved")
        self.assertIn(str(self.action_id), row["detail"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
