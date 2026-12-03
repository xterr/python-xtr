"""What an implementation of the translation contract tests itself with.

Install it with the ``testing`` extra. Nothing here is imported by the contract itself, so an
application that only depends on the interfaces never pays for it.
"""

from __future__ import annotations

from .translator_test_case import TranslatorTestCase

__all__ = ["TranslatorTestCase"]
