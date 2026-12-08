"""The root every error of the second sign-in step derives from."""

from __future__ import annotations

from typing import ClassVar

from xtr_security_core.exception import SecurityError

__all__ = ["TwoFactorError"]


class TwoFactorError(SecurityError):
    """Base class for every error this package raises.

    Catch this to handle anything the second sign-in step can go wrong with;
    catch a subclass to handle one cause. It derives from the family's
    :class:`~xtr_security_core.exception.SecurityError`, so one
    ``except SecurityError`` still catches everything the security family
    raises, the second step included.

    The errors a user can meet while a code is checked also derive from
    :class:`~xtr_security_core.exception.AuthenticationError`: the firewall
    answers only those, and lets any other error out of a login as a server
    error. Their public texts are keys of :attr:`TRANSLATION_DOMAIN`, apart
    from the family's own, so an application translates the two steps' messages
    separately.
    """

    #: The translation domain the public texts of the second step's errors are
    #: keys of.
    TRANSLATION_DOMAIN: ClassVar[str] = "two_factor"
