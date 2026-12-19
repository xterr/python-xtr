"""Configuration of the endpoint browsers send violation reports to."""

from __future__ import annotations

from dataclasses import dataclass

__all__ = ["ReportEndpointConfig"]


@dataclass(frozen=True, slots=True)
class ReportEndpointConfig:
    """How the violation report endpoint treats what browsers send it.

    It holds no setting yet: the endpoint, and what it can be told, arrive
    with the release that receives reports.
    """
