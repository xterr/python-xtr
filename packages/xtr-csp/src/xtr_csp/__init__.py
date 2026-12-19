"""A content security policy and browser security headers on every response.

A browser obeys what a response's headers tell it: which origins a page may
load scripts and styles from, whether it may be framed, how much of its URL a
link may leak. This package writes those headers on every response the
application sends, mints the per-request nonce an inline script needs, and
receives the violation reports browsers send back.
"""

from __future__ import annotations

from importlib.metadata import PackageNotFoundError, version

from .content_security_policy_parser import ContentSecurityPolicyParser
from .directive_set import DirectiveSet
from .exception import (
    CspError,
    InvalidConfigurationError,
    InvalidDirectiveError,
    InvalidInlineContentError,
    InvalidReportError,
    PolicySealedError,
)
from .nonce_generator import NonceGenerator
from .policy import Policy
from .policy_context import PolicyContext
from .policy_headers import PolicyHeaders
from .sha_computer import ShaComputer

try:
    __version__ = version("xtr-csp")
except PackageNotFoundError:  # pragma: no cover
    # Running from a source tree or a vendored copy, with no installed
    # metadata to read. Having no version is better than refusing to import.
    __version__ = "0+unknown"

__all__ = [
    "ContentSecurityPolicyParser",
    "CspError",
    "DirectiveSet",
    "InvalidConfigurationError",
    "InvalidDirectiveError",
    "InvalidInlineContentError",
    "InvalidReportError",
    "NonceGenerator",
    "Policy",
    "PolicyContext",
    "PolicyHeaders",
    "PolicySealedError",
    "ShaComputer",
    "__version__",
]
