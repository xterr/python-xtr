"""Console commands — needs xtr-console installed beside this package.

The translation bundle registers them when the console bundle is active.
"""

from __future__ import annotations

from .translation_debug_command import TranslationDebugCommand
from .translation_extract_command import TranslationExtractCommand
from .translation_lint_command import TranslationLintCommand
from .xliff_lint_command import XliffLintCommand

__all__ = [
    "TranslationDebugCommand",
    "TranslationExtractCommand",
    "TranslationLintCommand",
    "XliffLintCommand",
]
