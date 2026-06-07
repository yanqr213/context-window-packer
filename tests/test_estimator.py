import unittest

from context_window_packer.estimator import estimate_tokens


class EstimatorTests(unittest.TestCase):
    def test_empty_text_has_zero_tokens(self):
        self.assertEqual(estimate_tokens(""), 0)

    def test_estimate_increases_with_content(self):
        short = estimate_tokens("print('hi')")
        long = estimate_tokens("print('hi')\n" * 100)
        self.assertGreater(long, short)


if __name__ == "__main__":
    unittest.main()
