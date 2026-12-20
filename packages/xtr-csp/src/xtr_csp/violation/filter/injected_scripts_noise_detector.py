"""Reports of inline scripts that extensions and browser tools inject into a page."""

from __future__ import annotations

import re
from typing import TYPE_CHECKING, Final, final, override

from .noise_detector_interface import NoiseDetectorInterface

if TYPE_CHECKING:
    from xtr_http_message_contracts import ServerRequestInterface

    from xtr_csp.violation.report import Report

__all__ = ["InjectedScriptsNoiseDetector"]

#: The beginnings of what well-known extensions and developer tools inject.
_INJECTED: Final = tuple(
    re.compile(pattern)
    for pattern in (
        r"installGlobalHook\(window\)",
        r"var lastpass_it",
        r"Object\.defineProperty",
        r"var event_id",
        r"window\.oldSetTimeout=window\.setTimeout",
        r"_PostRPC\(\)",
        r"window\.devToolsOptions",
        r"AG_onLoad\s*=",
        r"var FuckAdBlo",
        r"var BlockAdBlo",
        r"attribute on DIV element",
        r"safeWindow:\{\}",
        r" abNoOp",
        r"var fake",
        r"\.Wondersh",
        r"videodownload2",
        r"jq_relocation",
        r"jQuery JavaScript",
        r"jquery\.base64\.js",
    )
)

#: What a browser names an inline script as: ``inline`` today, ``self`` in older browsers.
_INLINE: Final = frozenset({"inline", "self"})

#: The directives an inline script is blocked by — an element's or an event attribute's.
_SCRIPT_DIRECTIVES: Final = frozenset({"script-src", "script-src-elem", "script-src-attr"})


@final
class InjectedScriptsNoiseDetector(NoiseDetectorInterface):
    """Tells as noise a blocked inline script whose sample is what an extension injects.

    A browser sends the first characters of a blocked inline script as the
    report's sample, so a script the page never wrote is recognised by how it
    starts.
    """

    __slots__ = ()

    @override
    def match(self, report: Report, request: ServerRequestInterface) -> bool:
        """Tell whether ``report`` blocked an inline script an extension injected."""
        if report.blocked_uri not in _INLINE or report.script_sample is None:
            return False
        if report.effective_directive not in _SCRIPT_DIRECTIVES:
            return False
        return any(pattern.search(report.script_sample) for pattern in _INJECTED)
