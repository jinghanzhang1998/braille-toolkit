import importlib.util
import unittest

from braille_toolkit.formats import normalize_to_ascii
from braille_toolkit.translator import Translator
from braille_toolkit.validation import is_print_numeral_instead_of_braille


@unittest.skipUnless(importlib.util.find_spec("louis"), "liblouis bindings are not installed")
class TranslatorIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.translator = Translator()

    def test_real_ueb_translation_and_back_translation(self):
        self.translator.self_test()
        self.assertEqual(self.translator.translate("18", "grade1", "ascii"), "#ah")
        self.assertEqual(self.translator.back_translate("#ah", "grade1"), "18")

    def test_real_outputs_share_identical_cells(self):
        outputs = self.translator.translate_all("Hello, world.", "grade2")
        self.assertEqual(normalize_to_ascii(outputs["unicode"], "unicode"), outputs["ascii"])
        self.assertEqual(normalize_to_ascii(outputs["dots"], "dots"), outputs["ascii"])

    def test_print_math_numeral_is_distinguished_from_ueb(self):
        self.assertTrue(
            is_print_numeral_instead_of_braille(
                "204", "204", "grade1", translator=self.translator
            )
        )
        self.assertFalse(
            is_print_numeral_instead_of_braille(
                "#bjd", "204", "grade1", translator=self.translator
            )
        )


if __name__ == "__main__":
    unittest.main()
