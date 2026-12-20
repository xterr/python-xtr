"""Reports of what the application chose to stop hearing about."""

from __future__ import annotations

import re

# The container reads the constructor's annotations when it checks the argument the
# bundle gives it, so the types they name stay importable here.
from collections.abc import Mapping, Sequence  # noqa: TC003 -- read at runtime, as above
from typing import TYPE_CHECKING, Final, final, override
from urllib.parse import urlsplit

from xtr_csp.exception import InvalidConfigurationError

from .noise_detector_interface import NoiseDetectorInterface

if TYPE_CHECKING:
    from xtr_http_message_contracts import ServerRequestInterface

    from xtr_csp.violation.report import Report

__all__ = ["CustomRulesNoiseDetector"]

_SETTING: Final = "dismiss"
_ANY_DIRECTIVE: Final = "*"
_SLASH: Final = "/"


@final
class CustomRulesNoiseDetector(NoiseDetectorInterface):
    """Tells as noise a report blocking a domain, or a URL, the application dismissed.

    Some breaches are known and accepted — an analytics script a partner
    injects, an image host the policy keeps out on purpose — and reports of
    them only bury the rest. Each rule names what is dismissed and for which
    directives:

    ```python
    CustomRulesNoiseDetector(
        {
            "ads.example": ("script-src-elem", "img-src"),
            "/^https://cdn[.]tracker[.]example//": ("*",),
        }
    )
    ```

    A rule between slashes is a regular expression searched in the blocked
    URL — the outer slashes are stripped, so the ones inside need no escape;
    any other is a domain, matched exactly against the blocked URL's host
    — or, for a keyword such as ``inline``, against the keyword. ``("*",)``
    dismisses it for every directive.
    """

    __slots__ = ("_domains", "_expressions")

    def __init__(self, dismiss: Mapping[str, Sequence[str]]) -> None:
        """Dismiss, for each rule of ``dismiss``, the directives it names.

        Raises:
            InvalidConfigurationError: When a rule is empty, a regular
                expression does not compile, or a rule names no directive.
        """
        self._domains: dict[str, frozenset[str]] = {}
        self._expressions: list[tuple[re.Pattern[str], frozenset[str]]] = []
        for rule, directives in dismiss.items():
            if not directives:
                raise InvalidConfigurationError(_SETTING, f"{rule!r} names no directive")
            if not rule.startswith(_SLASH):
                if not rule:
                    raise InvalidConfigurationError(_SETTING, "a rule names no domain")
                self._domains[rule.lower()] = frozenset(directives)
                continue
            if len(rule) < len("/./") or not rule.endswith(_SLASH):
                raise InvalidConfigurationError(
                    _SETTING, f"{rule!r} starts a regular expression it does not end with /"
                )
            try:
                expression = re.compile(rule[1:-1])
            except re.error as error:
                raise InvalidConfigurationError(
                    _SETTING, f"{rule!r} is not a regular expression: {error}"
                ) from None
            self._expressions.append((expression, frozenset(directives)))

    @override
    def match(self, report: Report, request: ServerRequestInterface) -> bool:
        """Tell whether a rule dismisses what ``report`` blocked, for the directive that did."""
        blocked = report.blocked_uri
        directive = report.effective_directive
        if blocked is None or directive is None:
            return False
        directives = self._domains.get(_domain(blocked))
        if directives is not None and _covers(directives, directive):
            return True
        return any(
            _covers(directives, directive) and expression.search(blocked)
            for expression, directives in self._expressions
        )


def _domain(blocked: str) -> str:
    """Return the host of ``blocked``, or — a keyword, or what does not read as a URL — itself."""
    try:
        host = urlsplit(blocked).hostname
    except ValueError:
        host = None
    return host or blocked.lower()


def _covers(directives: frozenset[str], directive: str) -> bool:
    return _ANY_DIRECTIVE in directives or directive in directives
