import os
import tempfile
import unittest

from context_window_packer.config import default_config
from context_window_packer.filters import filter_candidate
from context_window_packer.scanner import scan, scan_manifest


class ScannerFilterTests(unittest.TestCase):
    def test_scan_ignores_generated_directories(self):
        with tempfile.TemporaryDirectory() as tmp:
            os.makedirs(os.path.join(tmp, ".git"))
            os.makedirs(os.path.join(tmp, "node_modules"))
            os.makedirs(os.path.join(tmp, "src"))
            write(os.path.join(tmp, ".git", "config"), "private")
            write(os.path.join(tmp, "node_modules", "lib.js"), "generated")
            write(os.path.join(tmp, "src", "app.py"), "print('ok')")

            paths = [item.rel_path for item in scan(tmp, default_config())]

        self.assertEqual(paths, ["src/app.py"])

    def test_manifest_reads_listed_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            write(os.path.join(tmp, "a.py"), "print('a')")
            write(os.path.join(tmp, "b.py"), "print('b')")
            manifest = os.path.join(tmp, "manifest.txt")
            write(manifest, "b.py\n")

            paths = [item.rel_path for item in scan_manifest(tmp, manifest, default_config())]

        self.assertEqual(paths, ["b.py"])

    def test_allow_and_deny_patterns_explain_exclusion(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "notes.txt")
            write(path, "notes")
            candidate = scan(tmp, default_config())[0]
            config = default_config()
            config["allow"] = ["src/**"]
            config["deny"] = ["*.txt"]

            filter_candidate(candidate, config)

        self.assertIn("not matched by allow rules", candidate.excluded_reasons)
        self.assertIn("denied by pattern *.txt", candidate.excluded_reasons)


def write(path, text):
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(text)


if __name__ == "__main__":
    unittest.main()
