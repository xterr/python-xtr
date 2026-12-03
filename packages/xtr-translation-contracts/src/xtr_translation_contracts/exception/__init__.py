"""The errors the translation contract names.

:class:`TranslationError` is the root every translation error derives from, including every one
an implementation adds, so catching it catches anything translating can go wrong with, whichever
package raised it.
"""

from __future__ import annotations

from .invalid_argument_error import InvalidArgumentError
from .translation_error import TranslationError

__all__ = ["InvalidArgumentError", "TranslationError"]
