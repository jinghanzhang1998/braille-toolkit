import unittest

from braille_toolkit.formats import (
    ascii_to_unicode,
    dots_to_ascii,
    dots_to_unicode,
    normalize_grade,
    normalize_to_ascii,
    unicode_to_ascii,
    unicode_to_dots,
)


class FormatTests(unittest.TestCase):
    def test_all_representations_preserve_the_same_cells(self):
        ascii_text = ",hello1 world4"
        unicode_text = ascii_to_unicode(ascii_text)
        dots_text = unicode_to_dots(unicode_text)
        self.assertEqual(unicode_to_ascii(unicode_text), ascii_text)
        self.assertEqual(dots_to_ascii(dots_text), ascii_text)
        self.assertEqual(dots_to_unicode(dots_text), unicode_text)
        self.assertEqual(normalize_to_ascii(unicode_text, "unicode"), ascii_text)
        self.assertEqual(normalize_to_ascii(dots_text, "dots"), ascii_text)

    def test_grade_aliases_are_normalized(self):
        self.assertEqual(normalize_grade("g1"), "grade1")
        self.assertEqual(normalize_grade("2"), "grade2")

    def test_invalid_dot_token_is_preserved_for_audit(self):
        self.assertEqual(dots_to_unicode("1-9"), "1-9")


if __name__ == "__main__":
    unittest.main()
