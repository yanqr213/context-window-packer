import json
import os
import tempfile
import unittest

from context_window_packer.config import default_config
from context_window_packer.report import render_agent_pack, render_bundle, render_json, render_manifest, render_markdown
from context_window_packer.scanner import scan
from context_window_packer.selector import build_plan


class SelectorReportTests(unittest.TestCase):
    def test_important_rule_prefers_file_with_budget(self):
        with tempfile.TemporaryDirectory() as tmp:
            write(os.path.join(tmp, "a.txt"), "plain notes\n" * 80)
            write(os.path.join(tmp, "src_main.py"), "def run():\n    return 1\n")
            config = default_config()
            config["important"] = ["src_main.py"]

            plan = build_plan(scan(tmp, config), config, budget=12)

        self.assertEqual(plan.selected[0].rel_path, "src_main.py")
        self.assertTrue(any("over budget" in reason for item in plan.excluded for reason in item.excluded_reasons))

    def test_near_duplicate_suppression(self):
        with tempfile.TemporaryDirectory() as tmp:
            text = "def run():\n    value = 1\n    return value\n"
            write(os.path.join(tmp, "a.py"), text)
            write(os.path.join(tmp, "b.py"), text)
            config = default_config()

            plan = build_plan(scan(tmp, config), config, budget=100)

        duplicate_reasons = [reason for item in plan.excluded for reason in item.excluded_reasons]
        self.assertTrue(any("duplicate of" in reason for reason in duplicate_reasons))

    def test_reports_include_selected_and_findings(self):
        with tempfile.TemporaryDirectory() as tmp:
            write(os.path.join(tmp, "app.py"), "secret: abcdabcdabcdabcd\n")
            config = default_config()
            plan = build_plan(scan(tmp, config), config, budget=100)

            markdown = render_markdown(plan)
            agent_pack = render_agent_pack(plan)
            bundle = json.loads(render_bundle(plan))
            data = json.loads(render_json(plan))

        self.assertIn("## Selected", markdown)
        self.assertIn("# Agent Context Pack", agent_pack)
        self.assertIn("## Copy Order", agent_pack)
        self.assertIn("## Safety Notes", agent_pack)
        self.assertEqual(bundle["metadata"]["format"], "context-bundle")
        self.assertEqual(bundle["files"][0]["path"], "app.py")
        self.assertIn("secret:", bundle["files"][0]["content"])
        self.assertEqual(data["findings"][0]["kind"], "secret")

    def test_manifest_output_can_be_reused(self):
        with tempfile.TemporaryDirectory() as tmp:
            write(os.path.join(tmp, "app.py"), "def run():\n    return 1\n")
            write(os.path.join(tmp, "notes.txt"), "plain notes\n" * 60)
            config = default_config()
            plan = build_plan(scan(tmp, config), config, budget=20)

            manifest = render_manifest(plan)

        self.assertIn("# context-window-packer manifest", manifest)
        self.assertIn("app.py", manifest)
        active_lines = [line for line in manifest.splitlines() if line and not line.startswith("#")]
        self.assertEqual([item.rel_path for item in plan.selected], active_lines)


def write(path, text):
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(text)


if __name__ == "__main__":
    unittest.main()
