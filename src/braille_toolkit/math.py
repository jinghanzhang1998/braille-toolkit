"""Deterministic math-text normalization before UEB translation.

The toolkit linearizes common LaTeX into explicit ASCII math. It does not claim
to produce Nemeth Code or another dedicated mathematics braille code.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Callable

from .errors import ResidualLatexError


ResidualHandler = Callable[[str], str]

_MATH_SIGNAL_RE = re.compile(
    r"(?:\$|\\(?:frac|dfrac|tfrac|cfrac|sqrt|binom|sum|prod|int|begin|\[|\())"
)
_RESIDUAL_COMMAND_RE = re.compile(r"\\[A-Za-z]+")
_SPACES_RE = re.compile(r"[ \t]{2,}")


@dataclass(frozen=True)
class MathNormalizationResult:
    """Auditable result of one math-normalization pass."""

    original: str
    text: str
    had_math: bool
    residual_commands: tuple[str, ...]
    rules_applied: tuple[str, ...]
    used_fallback: bool = False

    @property
    def is_clean(self) -> bool:
        return not self.residual_commands


def contains_math_markup(text: str) -> bool:
    """Return whether text contains a common LaTeX/math delimiter or command."""
    return bool(_MATH_SIGNAL_RE.search(text))


def find_residual_latex(text: str) -> tuple[str, ...]:
    """List remaining LaTeX commands after deterministic normalization."""
    return tuple(sorted(set(_RESIDUAL_COMMAND_RE.findall(text))))


def _replace_repeated(
    text: str,
    pattern: str,
    replacement: str,
    label: str,
    applied: list[str],
    limit: int = 32,
) -> str:
    for _ in range(limit):
        text, count = re.subn(pattern, replacement, text)
        if not count:
            break
        if label not in applied:
            applied.append(label)
    return text


def _replace(
    text: str,
    pattern: str,
    replacement: str,
    label: str,
    applied: list[str],
) -> str:
    text, count = re.subn(pattern, replacement, text)
    if count and label not in applied:
        applied.append(label)
    return text


def _apply_rules(text: str) -> tuple[str, tuple[str, ...]]:
    result = text
    applied: list[str] = []

    # Delimiters are removed, while the expression itself remains in place.
    for token in ("$$", r"\[", r"\]", r"\(", r"\)"):
        if token in result:
            result = result.replace(token, "")
            if "math-delimiters" not in applied:
                applied.append("math-delimiters")
    if "$" in result:
        result = result.replace("$", "")
        if "math-delimiters" not in applied:
            applied.append("math-delimiters")

    # Repetition handles nested expressions from the inside out.
    result = _replace_repeated(
        result,
        r"\\(?:dfrac|tfrac|cfrac|frac)\s*\{([^{}]*)\}\s*\{([^{}]*)\}",
        r"(\1)/(\2)",
        "fractions",
        applied,
    )
    result = _replace_repeated(
        result,
        r"\\sqrt\s*\[([^\[\]]+)\]\s*\{([^{}]*)\}",
        r"root(\1, \2)",
        "indexed-roots",
        applied,
    )
    result = _replace_repeated(
        result,
        r"\\sqrt\s*\{([^{}]*)\}",
        r"sqrt(\1)",
        "square-roots",
        applied,
    )
    result = _replace_repeated(
        result,
        r"\\binom\s*\{([^{}]*)\}\s*\{([^{}]*)\}",
        r"C(\1,\2)",
        "binomial",
        applied,
    )
    result = _replace_repeated(
        result,
        r"\\(?:text|textbf|textit|textrm|mathrm|mathbf|mathit)\s*\{([^{}]*)\}",
        r"\1",
        "text-wrappers",
        applied,
    )
    result = _replace_repeated(
        result,
        r"\\pmod\s*\{([^{}]*)\}",
        r"(mod \1)",
        "modulo",
        applied,
    )
    result = _replace_repeated(
        result,
        r"\\(?:overline|bar)\s*\{([^{}]*)\}",
        r"\1_bar",
        "overline",
        applied,
    )
    result = _replace_repeated(
        result,
        r"\\vec\s*\{([^{}]*)\}",
        r"vec(\1)",
        "vectors",
        applied,
    )
    result = _replace_repeated(
        result,
        r"\\hat\s*\{([^{}]*)\}",
        r"\1_hat",
        "hat",
        applied,
    )
    result = _replace_repeated(
        result,
        r"\\(?:boxed|framebox)\s*\{([^{}]*)\}",
        r"\1",
        "answer-boxes",
        applied,
    )

    result = _replace(result, r"\^\{([^{}]+)\}", r"^(\1)", "superscripts", applied)
    result = _replace(result, r"_\{([^{}]+)\}", r"_(\1)", "subscripts", applied)
    result = _replace(result, r"\\begin\s*\{[^{}]+\}", " ", "environments", applied)
    result = _replace(result, r"\\end\s*\{[^{}]+\}", " ", "environments", applied)

    replacements = (
        (r"\\(?:cdot|times)(?![A-Za-z])", "*", "multiplication"),
        (r"\\div(?![A-Za-z])", "/", "division"),
        (r"\\pm(?![A-Za-z])", "+-", "plus-minus"),
        (r"\\mp(?![A-Za-z])", "-+", "minus-plus"),
        (r"\\(?:leq|le)(?![A-Za-z])", "<=", "relations"),
        (r"\\(?:geq|ge)(?![A-Za-z])", ">=", "relations"),
        (r"\\neq(?![A-Za-z])", "!=", "relations"),
        (r"\\approx(?![A-Za-z])", "approximately", "relations"),
        (r"\\(?:ldots|cdots|dots)(?![A-Za-z])", "...", "ellipsis"),
        (r"\\infty(?![A-Za-z])", "infinity", "constants"),
        (r"\\sum(?![A-Za-z])", "sum", "large-operators"),
        (r"\\prod(?![A-Za-z])", "product", "large-operators"),
        (r"\\int(?![A-Za-z])", "integral", "large-operators"),
        (r"\\(?:left|right)(?![A-Za-z])", "", "sizing-commands"),
        (r"\\(?:quad|qquad)(?![A-Za-z])", " ", "spacing"),
        (r"\\[,;! ]", " ", "spacing"),
    )
    for pattern, replacement, label in replacements:
        result = _replace(result, pattern, replacement, label, applied)

    functions = "log|sin|cos|tan|ln|exp|lim|inf|sup|min|max|gcd|lcm"
    result = _replace(result, rf"\\({functions})(?![A-Za-z])", r"\1", "functions", applied)

    greek = (
        "alpha|beta|gamma|delta|epsilon|varepsilon|zeta|eta|theta|vartheta|"
        "iota|kappa|lambda|mu|nu|xi|pi|rho|sigma|tau|upsilon|phi|varphi|"
        "chi|psi|omega|Alpha|Beta|Gamma|Delta|Epsilon|Zeta|Eta|Theta|Iota|"
        "Kappa|Lambda|Mu|Nu|Xi|Pi|Rho|Sigma|Tau|Upsilon|Phi|Chi|Psi|Omega"
    )
    result = _replace(result, rf"\\({greek})(?![A-Za-z])", r"\1", "greek-letters", applied)

    result = _replace(result, r"\\\{", "(", "escaped-braces", applied)
    result = _replace(result, r"\\\}", ")", "escaped-braces", applied)
    result = _replace(result, r"\\\\", "; ", "line-breaks", applied)
    result = _replace(result, r"&", " ", "alignment", applied)
    result = _SPACES_RE.sub(" ", result)
    result = re.sub(r" *\n *", "\n", result)
    return result.strip(), tuple(applied)


def normalize_math_text(
    text: str,
    *,
    strict: bool = False,
    residual_handler: ResidualHandler | None = None,
) -> MathNormalizationResult:
    """Linearize common LaTeX while retaining an audit trail.

    A caller may inject ``residual_handler`` for expressions outside the
    deterministic rule set. The toolkit never calls a hosted model itself.
    """
    cleaned, rules = _apply_rules(text)
    residuals = find_residual_latex(cleaned)
    used_fallback = False

    if residuals and residual_handler is not None:
        supplied = residual_handler(text)
        if not isinstance(supplied, str) or not supplied.strip():
            raise ResidualLatexError("The residual handler returned no usable text.")
        cleaned, fallback_rules = _apply_rules(supplied)
        rules = tuple(dict.fromkeys((*rules, *fallback_rules)))
        residuals = find_residual_latex(cleaned)
        used_fallback = True

    if strict and residuals:
        commands = ", ".join(residuals)
        raise ResidualLatexError(f"Unsupported LaTeX remains after normalization: {commands}")

    return MathNormalizationResult(
        original=text,
        text=cleaned,
        had_math=contains_math_markup(text),
        residual_commands=residuals,
        rules_applied=rules,
        used_fallback=used_fallback,
    )


def preprocess_math(text: str, *, strict: bool = False) -> str:
    """Convenience wrapper returning only the normalized text."""
    return normalize_math_text(text, strict=strict).text
