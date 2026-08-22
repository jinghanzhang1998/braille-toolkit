import unittest

from braille_toolkit.formats import ascii_to_unicode, unicode_to_dots
from braille_toolkit.records import ConversionConfig, convert_record, extract_choices
from braille_toolkit.validation import validate_converted_record


class FakeTranslator:
    def translate(self, text, grade="grade1", output_format="ascii"):
        ascii_text = "#ah" if any(char.isdigit() for char in text) else "bank"
        if output_format == "ascii":
            return ascii_text
        unicode_text = ascii_to_unicode(ascii_text)
        if output_format == "unicode":
            return unicode_text
        return unicode_to_dots(unicode_text)


class RecordConversionTests(unittest.TestCase):
    def setUp(self):
        self.translator = FakeTranslator()

    def test_math_schema_preserves_source_and_normalizes_solution(self):
        record = {
            "id": "m1",
            "problem": r"Compute $\frac{3}{4}$.",
            "answer": "0.75",
            "solution": r"Use $\frac{3}{4}$.",
        }
        converted = convert_record(record, translator=self.translator)
        payload = converted["braille_toolkit"]
        self.assertEqual(payload["task"], "math")
        self.assertEqual(converted["problem"], record["problem"])
        self.assertEqual(payload["fields"]["question"]["normalized"], "Compute (3)/(4).")
        self.assertEqual(payload["fields"]["solution"]["normalized"], "Use (3)/(4).")
        self.assertEqual(len(payload["fields"]["answers"]), 1)
        self.assertEqual(validate_converted_record(converted), [])

    def test_qa_metadata_choices_keep_labels_and_multiple_gold_answers(self):
        record = {
            "id": "q1",
            "question": "Where is money deposited?",
            "metadata": {
                "choices": [
                    {"label": "A", "text": "bank"},
                    {"label": "B", "text": "library"},
                ]
            },
            "golden_answers": ["bank", "a bank"],
        }
        converted = convert_record(
            record,
            ConversionConfig(task="qa"),
            translator=self.translator,
        )
        fields = converted["braille_toolkit"]["fields"]
        self.assertEqual(fields["choices"][0]["normalized"], "A) bank")
        self.assertEqual(fields["choices"][1]["normalized"], "B) library")
        self.assertEqual(len(fields["answers"]), 2)
        self.assertEqual(validate_converted_record(converted), [])

    def test_direct_string_choices_are_supported(self):
        key, choices = extract_choices({"choices": ["bank", "library"]})
        self.assertEqual(key, "choices")
        self.assertEqual([choice.rendered() for choice in choices], ["A) bank", "B) library"])


if __name__ == "__main__":
    unittest.main()
