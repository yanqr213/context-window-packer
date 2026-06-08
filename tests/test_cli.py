import json
import os
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO

from context_window_packer.cli import run


class CliTests(unittest.TestCase):
    def test_cli_writes_output_and_creates_parent(self):
        with tempfile.TemporaryDirectory() as tmp:
            write(os.path.join(tmp, "app.py"), "def run():\n    return 1\n")
            output = os.path.join(tmp, "nested", "plan.json")

            code = run([tmp, "--format", "json", "--output", output])

            with open(output, "r", encoding="utf-8") as handle:
                data = json.load(handle)
        self.assertEqual(code, 0)
        self.assertEqual(data["selected"][0]["path"], "app.py")

    def test_cli_writes_agent_pack(self):
        with tempfile.TemporaryDirectory() as tmp:
            write(os.path.join(tmp, "app.py"), "def run():\n    return 1\n")
            output = os.path.join(tmp, "nested", "agent-pack.md")

            code = run([tmp, "--format", "agent", "--output", output])

            with open(output, "r", encoding="utf-8") as handle:
                content = handle.read()
        self.assertEqual(code, 0)
        self.assertIn("# Agent Context Pack", content)
        self.assertIn("`app.py`", content)

    def test_cli_writes_context_bundle(self):
        with tempfile.TemporaryDirectory() as tmp:
            write(os.path.join(tmp, "app.py"), "def run():\n    return 1\n")
            output = os.path.join(tmp, "nested", "context-bundle.json")

            code = run([tmp, "--format", "bundle", "--output", output])

            with open(output, "r", encoding="utf-8") as handle:
                data = json.load(handle)
        self.assertEqual(code, 0)
        self.assertEqual(data["metadata"]["generated_by"], "context-window-packer")
        self.assertEqual(data["files"][0]["path"], "app.py")
        self.assertIn("def run", data["files"][0]["content"])

    def test_check_fails_for_findings(self):
        with tempfile.TemporaryDirectory() as tmp:
            write(os.path.join(tmp, "app.py"), "secret: abcdabcdabcdabcd\n")

            code = quiet_run([tmp, "--check"])

        self.assertEqual(code, 2)

    def test_check_fails_for_empty_selection(self):
        with tempfile.TemporaryDirectory() as tmp:
            write(os.path.join(tmp, "app.py"), "def run():\n    return 1\n")
            config = os.path.join(tmp, "rules.json")
            write(config, json.dumps({"allow": ["docs/**"]}))

            code = quiet_run([tmp, "--config", config, "--check"])

        self.assertEqual(code, 2)

    def test_check_fails_when_candidates_exceed_budget(self):
        with tempfile.TemporaryDirectory() as tmp:
            write(os.path.join(tmp, "a.py"), "print('a')\n" * 20)
            write(os.path.join(tmp, "b.py"), "print('b')\n" * 20)

            code = quiet_run([tmp, "--budget", "30", "--check"])

        self.assertEqual(code, 2)


def write(path, text):
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(text)


def quiet_run(args):
    with redirect_stdout(StringIO()):
        return run(args)


if __name__ == "__main__":
    unittest.main()
