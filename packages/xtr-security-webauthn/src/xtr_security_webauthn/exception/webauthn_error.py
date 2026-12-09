"""The root every error of the passkey package derives from."""

from __future__ import annotations

from xtr_security_core.exception import SecurityError

__all__ = ["WebauthnError"]


class WebauthnError(SecurityError):
    """Base class for every error this package raises.

    Catch this to handle anything a passkey ceremony can go wrong with; catch a
    subclass to handle one cause. It derives from the family's
    :class:`~xtr_security_core.exception.SecurityError`, so one
    ``except SecurityError`` still catches everything the security family
    raises, passkeys included.

    The errors met while a passport is checked also derive from
    :class:`~xtr_security_core.exception.AuthenticationError`: the firewall
    answers only those, and lets any other error out of a login as a server
    error.
    """
