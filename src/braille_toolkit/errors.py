"""Public exception types for Braille Toolkit."""


class BrailleToolkitError(RuntimeError):
    """Base class for toolkit failures."""


class LiblouisUnavailableError(BrailleToolkitError):
    """Raised when the liblouis Python bindings cannot be imported."""


class TranslationError(BrailleToolkitError):
    """Raised when liblouis translation or back-translation fails."""


class ResidualLatexError(BrailleToolkitError):
    """Raised when strict math normalization leaves unsupported LaTeX."""


class RecordSchemaError(BrailleToolkitError):
    """Raised when an input record has no usable task fields."""
