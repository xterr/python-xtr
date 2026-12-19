"""Every error this library raises.

All of them derive from :class:`CspError`, so one ``except`` catches
anything building a policy or writing a security header can go wrong with,
and a narrower one handles a single cause.
"""

from __future__ import annotations

from .csp_error import CspError
from .invalid_configuration_error import InvalidConfigurationError
from .invalid_directive_error import InvalidDirectiveError
from .invalid_inline_content_error import InvalidInlineContentError
from .invalid_report_error import InvalidReportError
from .policy_sealed_error import PolicySealedError

__all__ = [
    "CspError",
    "InvalidConfigurationError",
    "InvalidDirectiveError",
    "InvalidInlineContentError",
    "InvalidReportError",
    "PolicySealedError",
]
