import unittest

from braille_toolkit.validation import (
    is_probably_print_english,
    strip_trailing_print_period,
)


class ValidationTests(unittest.TestCase):
    def test_uppercase_is_unambiguous_but_digits_are_valid_brf_cells(self):
        self.assertTrue(is_probably_print_english("Bank"))
        self.assertFalse(is_probably_print_english("#bjd"))
        self.assertFalse(is_probably_print_english("d4c4"))

    def test_trailing_print_period_is_separate_and_auditable(self):
        self.assertEqual(strip_trailing_print_period("washington."), ("washington", True))
        self.assertEqual(strip_trailing_print_period(",stra.!burg"), (",stra.!burg", False))
        self.assertEqual(strip_trailing_print_period("d4c4"), ("d4c4", False))


if __name__ == "__main__":
    unittest.main()
