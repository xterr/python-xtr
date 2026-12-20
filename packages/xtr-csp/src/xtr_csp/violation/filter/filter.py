"""Every noise detector, asked in turn about each violation report."""

from __future__ import annotations

from typing import TYPE_CHECKING, final

if TYPE_CHECKING:
    from collections.abc import Sequence

    from xtr_http_message_contracts import ServerRequestInterface

    from xtr_csp.violation.report import Report

    from .noise_detector_interface import NoiseDetectorInterface

__all__ = ["Filter"]


@final
class Filter:
    """Drops a violation report any of its detectors tells is noise.

    The bundle builds it from every service tagged ``csp.report_filter``: the
    detectors its configuration selects, a detector of the application's own
    rules when it dismisses any, and whatever detector the application tags
    itself.
    """

    __slots__ = ("_noise_detectors",)

    def __init__(self, noise_detectors: Sequence[NoiseDetectorInterface]) -> None:
        """Ask ``noise_detectors``, in order, about each report."""
        self._noise_detectors = tuple(noise_detectors)

    def filter(self, report: Report, request: ServerRequestInterface) -> bool:
        """Tell whether ``report``, posted with ``request``, is noise to drop unread."""
        return any(detector.match(report, request) for detector in self._noise_detectors)
