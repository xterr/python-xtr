"""The hand-written build output the tests hand out."""

from __future__ import annotations

from pathlib import Path
from typing import Final

__all__ = ["DIST"]

DIST: Final = Path(__file__).resolve().parents[1] / "fixtures" / "dist"
"""What a build wrote for the Vite manifest fixture: its scripts and stylesheets, no image.

``assets/logo-E5.svg`` and ``assets/style-F6.css``, which the manifest names, are missing,
as a file a build named but nobody copied would be.
"""
