"""The hand-written build manifests the tests read."""

from __future__ import annotations

from pathlib import Path
from typing import Final

__all__ = ["FLAT_MANIFEST", "VITE_MANIFEST"]

_MANIFESTS: Final = Path(__file__).resolve().parents[1] / "fixtures" / "manifests"

VITE_MANIFEST: Final = _MANIFESTS / "vite.json"
"""A manifest in the build tool's format: entries, shared chunks, a lazy chunk and an asset."""

FLAT_MANIFEST: Final = _MANIFESTS / "flat.json"
"""A plain map of one logical path to its built file."""
