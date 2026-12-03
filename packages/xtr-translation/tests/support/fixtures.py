"""Where the translation files the tests read live."""

from __future__ import annotations

from pathlib import Path

__all__ = ["FIXTURES"]

FIXTURES = Path(__file__).parent.parent / "fixtures"
