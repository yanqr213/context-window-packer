import unittest

from context_window_packer.findings import redact, scan_findings
from context_window_packer.models import FileCandidate


class FindingsTests(unittest.TestCase):
    def test_secret_and_email_are_found_and_redacted(self):
        candidate = FileCandidate(
            path="app.py",
            rel_path="app.py",
            size=1,
            text="API_KEY='abcdabcdabcdabcd'\nowner='dev@local.test'\n",
        )

        findings = scan_findings(candidate)

        self.assertEqual(len(findings), 2)
        self.assertIn("[redacted]", findings[0].snippet)
        self.assertIn("[redacted-email]", findings[1].snippet)

    def test_redact_masks_jwt_like_token(self):
        sample_value = "eyJ" + "aaaaaaaa.aaaaaaaaaaaa.bbbbbbbbbbbb"
        self.assertEqual(redact(sample_value), "[redacted-jwt]")


if __name__ == "__main__":
    unittest.main()
