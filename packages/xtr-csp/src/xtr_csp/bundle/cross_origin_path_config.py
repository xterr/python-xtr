"""Configuration of the cross-origin policies of the pages under one path."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Final

from xtr_csp.exception import InvalidConfigurationError

from ._structured_fields import check_string

__all__ = ["CrossOriginPathConfig"]

_EMBEDDER: Final = "Cross-Origin-Embedder-Policy"
_OPENER: Final = "Cross-Origin-Opener-Policy"
_RESOURCE: Final = "Cross-Origin-Resource-Policy"
_REPORT_ONLY: Final = "-Report-Only"

# The values each header takes; a browser ignores any other, leaving the page unisolated.
_EMBEDDER_VALUES: Final = ("unsafe-none", "require-corp", "credentialless")
_OPENER_VALUES: Final = (
    "unsafe-none",
    "same-origin-allow-popups",
    "same-origin",
    "noopener-allow-popups",
)
_RESOURCE_VALUES: Final = ("same-site", "same-origin", "cross-origin")


@dataclass(frozen=True, slots=True)
class CrossOriginPathConfig:
    """The cross-origin policies a page under one path is sent.

    A page isolated from other origins — its embedder and opener policies
    both strict — gets features a browser keeps from every other page, such
    as shared memory between workers. The resource policy says which sites
    may load a response at all.

    Attributes:
        coep: The embedder policy: which cross-origin resources the page may
            load.
        coop: The opener policy: whether a page of another origin it opens,
            or that opens it, shares its browsing context.
        corp: The resource policy: which sites may load this response.
        report_only: Whether the embedder and opener policies are only
            reported on, through their ``-Report-Only`` headers, rather than
            enforced. The resource policy has no such variant.
        report_to: The reporting group the embedder and opener policies
            report breaches to, one ``reporting_endpoints`` names.
    """

    coep: str | None = None
    coop: str | None = None
    corp: str | None = None
    report_only: bool = False
    report_to: str | None = None

    def __post_init__(self) -> None:
        """Refuse a value its header does not take, or reporting with nothing to report on.

        Raises:
            InvalidConfigurationError: Naming the setting at fault.
        """
        for setting, value, allowed in (
            ("coep", self.coep, _EMBEDDER_VALUES),
            ("coop", self.coop, _OPENER_VALUES),
            ("corp", self.corp, _RESOURCE_VALUES),
        ):
            if value is not None and value not in allowed:
                raise InvalidConfigurationError(
                    setting, f"{value!r} is none of {', '.join(allowed)}"
                )
        reports = self.coep is not None or self.coop is not None
        if self.report_to is not None and not reports:
            raise InvalidConfigurationError(
                "report_to", "only the embedder and opener policies report, and neither is set"
            )
        if self.report_to is not None:
            check_string("report_to", self.report_to)
        if self.report_only and not reports:
            raise InvalidConfigurationError(
                "report_only", "only the embedder and opener policies report, and neither is set"
            )

    def headers(self) -> Mapping[str, str]:
        """Return the headers a page under the path is sent, each name mapped to its value."""
        suffix = _REPORT_ONLY if self.report_only else ""
        reporting = "" if self.report_to is None else f'; report-to="{self.report_to}"'
        headers: dict[str, str] = {}
        if self.coep is not None:
            headers[_EMBEDDER + suffix] = self.coep + reporting
        if self.coop is not None:
            headers[_OPENER + suffix] = self.coop + reporting
        if self.corp is not None:
            headers[_RESOURCE] = self.corp
        return headers
