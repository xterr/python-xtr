"""Whether the Gotenberg server can make documents, as it reports at ``/health``."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Final, cast, final

from .json_value import JsonValue

__all__ = ["HealthStatus"]

_UP: Final = "up"


@final
@dataclass(frozen=True, slots=True)
class HealthStatus:
    """Whether the Gotenberg server can make documents, and what each of its engines said.

    Gotenberg checks each engine it runs — Chromium, LibreOffice — and is up only while every
    one is. An engine it has not started yet counts as up, since it starts on demand.
    """

    up: bool
    details: Mapping[str, JsonValue]
    """Each engine's name mapped to what it reported: its ``status``, the ``timestamp`` it was
    checked at and, once down, the ``error`` that took it down."""

    @classmethod
    def parse(cls, document: Mapping[str, object]) -> HealthStatus:
        """Read the JSON object Gotenberg answers ``/health`` with.

        Args:
            document: The decoded answer: ``{"status": "up", "details": {...}}``.

        Returns:
            The health it reports: up only when its ``status`` says so.
        """
        details = document.get("details")
        return cls(
            document.get("status") == _UP,
            # Decoded from JSON, so an object holds JSON values under text keys only.
            cast("dict[str, JsonValue]", details) if isinstance(details, dict) else {},
        )
