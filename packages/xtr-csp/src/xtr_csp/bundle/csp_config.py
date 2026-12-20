"""Configuration for :class:`~xtr_csp.bundle.csp_bundle.CspBundle`."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Final, Literal

from xtr_csp.exception import InvalidConfigurationError
from xtr_csp.policy import Policy

from ._structured_fields import check_key, check_string
from .clickjacking_config import ClickjackingConfig
from .cross_origin_isolation_config import CrossOriginIsolationConfig
from .report_endpoint_config import ReportEndpointConfig

__all__ = ["CspConfig"]

_HASH_ALGORITHMS: Final = ("sha256", "sha384", "sha512")
_REFERRER_POLICIES: Final = frozenset(
    {
        "no-referrer",
        "no-referrer-when-downgrade",
        "origin",
        "origin-when-cross-origin",
        "same-origin",
        "strict-origin",
        "strict-origin-when-cross-origin",
        "unsafe-url",
    }
)


def _no_directives() -> dict[str, tuple[str, ...] | bool | str]:
    return {}


def _no_endpoints() -> dict[str, str]:
    return {}


def _no_features() -> dict[str, tuple[str, ...]]:
    return {}


@dataclass(frozen=True, slots=True)
class CspConfig:
    """The content security policy, and the other security headers, every response is sent.

    With no configuration nothing is sent: a policy only the application
    knows the pages of could break every one of them. A strict start:

    ```python
    CspConfig(
        enforce={
            "default-src": ("self",),
            "object-src": ("none",),
            "base-uri": ("self",),
            "frame-ancestors": ("none",),
        },
        content_type_nosniff=True,
    )
    ```

    Keywords are written bare — ``self``, ``none``, ``strict-dynamic`` — and
    quoted when the header is written. A policy restricting scripts or styles
    gets the request's nonce added to ``script-src`` and ``style-src``, and
    the response is made private, so no shared cache hands one visitor's nonce
    to another.

    Attributes:
        enforce: The policy the browser enforces, each directive mapped to its
            sources, ``True`` for a flag, or a group name for ``report-to``.
        report: A policy the browser only reports breaches of, written the
            same way: try a stricter policy here before enforcing it.
        hosts: The hosts whose responses carry the policies, matched
            exactly; none means every host.
        content_types: The media types of the responses that carry them, such
            as ``text/html``; none means every type.
        hash_algorithm: The hash inline code allowed by its hash is named by.
        reporting_endpoints: Each reporting group a ``report-to`` names,
            mapped to the URL its reports go to, sent as
            ``Reporting-Endpoints``.
        report_endpoint: How the violation report endpoint treats reports.
        clickjacking: Which pages other sites may frame.
        content_type_nosniff: Whether every response is sent
            ``X-Content-Type-Options: nosniff``, so a browser never runs a
            file as a type it guessed.
        referrer_policy: The ``Referrer-Policy`` every response is sent, the
            preferred policy last: a browser uses the last one it knows.
            None sends no header.
        permissions_policy: Each browser feature mapped to the origins allowed
            it — ``()`` for none, ``("self",)`` for the application, ``("*",)``
            for any — sent as ``Permissions-Policy``.
        cross_origin_isolation: The cross-origin policies of each path's pages.
    """

    enforce: Mapping[str, tuple[str, ...] | bool | str] = field(default_factory=_no_directives)
    report: Mapping[str, tuple[str, ...] | bool | str] = field(default_factory=_no_directives)
    hosts: tuple[str, ...] = ()
    content_types: tuple[str, ...] = ()
    hash_algorithm: Literal["sha256", "sha384", "sha512"] = "sha256"
    reporting_endpoints: Mapping[str, str] = field(default_factory=_no_endpoints)
    report_endpoint: ReportEndpointConfig = field(default_factory=ReportEndpointConfig)
    clickjacking: ClickjackingConfig = field(default_factory=ClickjackingConfig)
    content_type_nosniff: bool = False
    referrer_policy: tuple[str, ...] = ()
    permissions_policy: Mapping[str, tuple[str, ...]] = field(default_factory=_no_features)
    cross_origin_isolation: CrossOriginIsolationConfig = field(
        default_factory=CrossOriginIsolationConfig
    )

    def __post_init__(self) -> None:
        """Refuse a value a browser cannot read, or a header cannot carry.

        Checked here, as the container is built, rather than as a response is
        written: a line break in a header value would fail every response.

        Raises:
            InvalidDirectiveError: A policy names a directive that does not
                exist, or gives one a value it does not take or the header
                cannot carry.
            InvalidConfigurationError: Naming any other setting at fault.
        """
        _ = Policy.from_mapping(self.enforce)
        _ = Policy.from_mapping(self.report)
        if self.hash_algorithm not in _HASH_ALGORITHMS:
            raise InvalidConfigurationError(
                "hash_algorithm",
                f"{self.hash_algorithm!r} is none of {', '.join(_HASH_ALGORITHMS)}",
            )
        for policy in self.referrer_policy:
            if policy not in _REFERRER_POLICIES:
                raise InvalidConfigurationError(
                    "referrer_policy", f"{policy!r} is not a referrer policy a browser knows"
                )
        for group, url in self.reporting_endpoints.items():
            if not group or not url:
                raise InvalidConfigurationError(
                    "reporting_endpoints",
                    f"the group {group!r} needs a name and a URL to send its reports to",
                )
            check_key("reporting_endpoints", group)
            check_string("reporting_endpoints", url)
        for feature, origins in self.permissions_policy.items():
            check_key("permissions_policy", feature)
            for origin in origins:
                check_string("permissions_policy", origin)
