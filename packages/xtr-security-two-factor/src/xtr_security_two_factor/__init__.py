"""A second sign-in step for xtr security, after the first factor.

A user who enrolled a second factor signs in in two steps. The first factor — a
password, an OpenID Connect login — leaves a pending token that can do nothing
but finish the second step or abandon it, and a code from an authenticator app,
a backup code or a trusted device finishes it.

:class:`TwoFactorToken` is that pending token, created by a
:class:`TwoFactorTokenFactoryInterface`; :class:`PendingTokenRefreshListener`
keeps it signed in while the firewall reloads its user between the steps. The
events the step announces are re-exported here, with
:class:`TwoFactorAuthenticationEvents`, the names they are dispatched under;
the errors live in :mod:`xtr_security_two_factor.exception`.
"""

from __future__ import annotations

from importlib.metadata import PackageNotFoundError, version

from .authentication.token import (
    TwoFactorToken,
    TwoFactorTokenFactory,
    TwoFactorTokenFactoryInterface,
    TwoFactorTokenInterface,
)
from .event import (
    BackupCodeConsumedEvent,
    TrustedDeviceAddedEvent,
    TrustedDeviceTheftEvent,
    TwoFactorAuthenticationAttemptEvent,
    TwoFactorAuthenticationCompleteEvent,
    TwoFactorAuthenticationEvent,
    TwoFactorAuthenticationFailureEvent,
    TwoFactorAuthenticationFormEvent,
    TwoFactorAuthenticationRequiredEvent,
    TwoFactorAuthenticationSkippedEvent,
    TwoFactorAuthenticationSuccessEvent,
    TwoFactorCodeCheckEvent,
    TwoFactorCodeEvent,
    TwoFactorCodeInvalidEvent,
    TwoFactorCodeReusedEvent,
    TwoFactorCodeValidEvent,
)
from .event_listener import PendingTokenRefreshListener
from .two_factor_authentication_events import TwoFactorAuthenticationEvents

__all__ = [
    "BackupCodeConsumedEvent",
    "PendingTokenRefreshListener",
    "TrustedDeviceAddedEvent",
    "TrustedDeviceTheftEvent",
    "TwoFactorAuthenticationAttemptEvent",
    "TwoFactorAuthenticationCompleteEvent",
    "TwoFactorAuthenticationEvent",
    "TwoFactorAuthenticationEvents",
    "TwoFactorAuthenticationFailureEvent",
    "TwoFactorAuthenticationFormEvent",
    "TwoFactorAuthenticationRequiredEvent",
    "TwoFactorAuthenticationSkippedEvent",
    "TwoFactorAuthenticationSuccessEvent",
    "TwoFactorCodeCheckEvent",
    "TwoFactorCodeEvent",
    "TwoFactorCodeInvalidEvent",
    "TwoFactorCodeReusedEvent",
    "TwoFactorCodeValidEvent",
    "TwoFactorToken",
    "TwoFactorTokenFactory",
    "TwoFactorTokenFactoryInterface",
    "TwoFactorTokenInterface",
    "__version__",
]

try:
    __version__ = version("xtr-security-two-factor")
except PackageNotFoundError:  # pragma: no cover
    # Running from a source tree with no installed metadata to read; having no
    # version is better than refusing to import.
    __version__ = "0+unknown"
