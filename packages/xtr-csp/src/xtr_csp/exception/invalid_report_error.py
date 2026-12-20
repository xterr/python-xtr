"""A violation report arrived in a shape no browser sends."""

from __future__ import annotations

from .csp_error import CspError

__all__ = ["InvalidReportError"]


class InvalidReportError(CspError, ValueError):
    """A violation report arrived in a shape no browser sends.

    Anyone may post to the report endpoint, so what arrives is read as a
    stranger's input: a body that is not JSON, that holds no report, or whose
    fields have the wrong types is refused rather than half read.

    Attributes:
        reason: What is wrong with the report.
    """

    reason: str

    def __init__(self, reason: str) -> None:
        """Record what is wrong with the report."""
        self.reason = reason
        super().__init__(f"invalid violation report: {reason}")
