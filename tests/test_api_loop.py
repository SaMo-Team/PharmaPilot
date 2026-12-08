import anthropic
import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

from pharmapilot_agent import config, loop, store


def make_response(text="Test report", usage=None):
    return SimpleNamespace(
        content=[SimpleNamespace(type="text", text=text)],
        stop_reason="end_turn",
        usage=SimpleNamespace(
            input_tokens=100,
            output_tokens=50,
            cache_creation_input_tokens=20,
            cache_read_input_tokens=10,
            **(usage or {}),
        ),
    )


def make_client(response):
    create = Mock(return_value=response)
    client = SimpleNamespace(
        beta=SimpleNamespace(
            messages=SimpleNamespace(create=create)
        )
    )
    return client, create


class FakeConnectionError(Exception):
    pass


class FakeStatusError(Exception):
    def __init__(self):
        self.status_code = 429
        self.message = "Simulated API error"


class ApiLoopTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.app_db = Path(self.tmp.name) / "app.db"

        self.assertTrue(
            config.FACTORY_DB.is_file(),
            "Factory database is missing",
        )

    def run_with_client(self, client):
        return loop.run_goal(
            "Test API run",
            source="cli",
            client=client,
            app_db=self.app_db,
            factory_db=config.FACTORY_DB,
            record=False,
        )

    def test_success_records_status_usage_and_cost(self):
        response = make_response()
        client, _ = make_client(response)

        result = self.run_with_client(client)

        self.assertEqual(result["status"], "done")
        self.assertEqual(result["final_text"], "Test report")
        self.assertEqual(result["usage"]["input_tokens"], 100)
        self.assertEqual(result["usage"]["output_tokens"], 50)
        self.assertEqual(result["cost_usd"], config.cost_usd(result["usage"]))

        with closing(store.connect(self.app_db)) as conn:
            saved = store.get_run(conn, result["run_id"])

        self.assertEqual(saved["status"], "done")
        self.assertEqual(saved["final_text"], "Test report")
        self.assertEqual(saved["usage"], result["usage"])

    def test_connection_error_marks_run_failed(self):
        client, _ = make_client(make_response())

        with patch.object(
            anthropic, "APIConnectionError", FakeConnectionError
        ):
            client.beta.messages.create.side_effect = FakeConnectionError(
                "Simulated connection failure"
            )
            result = self.run_with_client(client)

        self.assertEqual(result["status"], "failed")
        self.assertIn("Could not reach the Claude API", result["final_text"])

        with closing(store.connect(self.app_db)) as conn:
            saved = store.get_run(conn, result["run_id"])

        self.assertEqual(saved["status"], "failed")
        self.assertTrue(
            any(step["name"] == "api_connection" for step in saved["steps"])
        )

    def test_api_status_error_marks_run_failed(self):
        client, _ = make_client(make_response())

        with patch.object(
            anthropic, "APIStatusError", FakeStatusError
        ):
            client.beta.messages.create.side_effect = FakeStatusError()
            result = self.run_with_client(client)

        self.assertEqual(result["status"], "failed")
        self.assertIn("429", result["final_text"])

        with closing(store.connect(self.app_db)) as conn:
            saved = store.get_run(conn, result["run_id"])

        self.assertEqual(saved["status"], "failed")
        self.assertTrue(
            any(step["name"] == "api_status" for step in saved["steps"])
        )

    def test_tool_budget_forces_no_tool_choice(self):
        response = make_response()
        client, create = make_client(response)

        with patch.object(config, "MAX_TOOL_CALLS", 0):
            result = self.run_with_client(client)

        self.assertEqual(result["status"], "done")
        self.assertEqual(result["tool_calls"], 0)
        self.assertEqual(
            create.call_args.kwargs["tool_choice"],
            {"type": "none"},
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
