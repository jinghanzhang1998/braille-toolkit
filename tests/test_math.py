import unittest

from braille_toolkit.errors import ResidualLatexError
from braille_toolkit.math import normalize_math_text, preprocess_math


class MathNormalizationTests(unittest.TestCase):
    def test_common_math_is_linearized(self):
        source = r"Find $\frac{3}{4} + \sqrt{9} + x^{2} \geq 4$."
        result = normalize_math_text(source)
        self.assertEqual(result.text, "Find (3)/(4) + sqrt(9) + x^(2) >= 4.")
        self.assertTrue(result.had_math)
        self.assertTrue(result.is_clean)

    def test_nested_fractions_are_processed_inside_out(self):
        self.assertEqual(
            preprocess_math(r"Simplify $\frac{\frac{1}{2}}{3}$.", strict=True),
            "Simplify ((1)/(2))/(3).",
        )

    def test_unknown_commands_are_visible_and_strict_mode_fails(self):
        result = normalize_math_text(r"Compute $\mystery{x}$.")
        self.assertEqual(result.residual_commands, (r"\mystery",))
        with self.assertRaises(ResidualLatexError):
            normalize_math_text(r"Compute $\mystery{x}$.", strict=True)

    def test_user_supplied_residual_handler_is_provider_neutral(self):
        result = normalize_math_text(
            r"Compute $\mystery{x}$.",
            strict=True,
            residual_handler=lambda _: "Compute mystery(x).",
        )
        self.assertEqual(result.text, "Compute mystery(x).")
        self.assertTrue(result.used_fallback)


if __name__ == "__main__":
    unittest.main()
