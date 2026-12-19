"""Reports of resources a browser, or an extension in it, loaded on its own."""

from __future__ import annotations

from typing import TYPE_CHECKING, Final, final, override

from .noise_detector_interface import NoiseDetectorInterface

if TYPE_CHECKING:
    from xtr_http_message_contracts import ServerRequestInterface

    from xtr_csp.violation.report import Report

__all__ = ["SchemesNoiseDetector"]

#: The schemes of what extensions and browsers load into a page, which the page never asked for.
_SCHEMES: Final = frozenset(
    {
        "chrome-extension",
        "moz-extension",
        "safari-extension",
        "safari-web-extension",
        "ms-browser-extension",
        "about",
        "view-source",
        "resource",
        "chromeinvokeimmediate",
        "chromenull",
        "webviewprogressproxy",
        "mxaddon-pkg",
        "jar",
        "symres",
    }
)


@final
class SchemesNoiseDetector(NoiseDetectorInterface):
    """Tells as noise a report blocking a URL of an extension's or the browser's own scheme.

    An extension's script runs in the page and is held to its policy, though
    the page has no say in it; nothing the application changes would stop the
    report.
    """

    __slots__ = ()

    @override
    def match(self, report: Report, request: ServerRequestInterface) -> bool:
        """Tell whether ``report`` blocked a URL of one of those schemes."""
        if report.blocked_uri is None:
            return False
        scheme, colon, _ = report.blocked_uri.partition(":")
        return bool(colon) and scheme.lower() in _SCHEMES
