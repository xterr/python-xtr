"""Codes from an authenticator app: time-based one-time passwords, as RFC 6238 defines them.

:class:`TotpConfiguration` is the shape of an app's codes and the secret they are
computed from; :class:`TotpAuthenticator` (a :class:`TotpAuthenticatorInterface`)
checks a code against the current time step and the steps around it, and draws a
new secret; :func:`provisioning_uri` writes the ``otpauth://`` URI an app is
enrolled with. :class:`TotpEnrollment` begins an enrolment — a fresh secret,
encrypted and stored unconfirmed, handed back once as a
:class:`TotpEnrollmentState` — and confirms it with a first code.
:class:`TotpAuthenticatorTwoFactorProvider` is the second step's provider of it,
named ``totp``.
"""

from __future__ import annotations

from .provisioning_uri import provisioning_uri
from .totp_authenticator import TotpAuthenticator
from .totp_authenticator_interface import TotpAuthenticatorInterface
from .totp_authenticator_two_factor_provider import TotpAuthenticatorTwoFactorProvider
from .totp_configuration import TotpConfiguration
from .totp_enrollment import TotpEnrollment
from .totp_enrollment_state import TotpEnrollmentState

__all__ = [
    "TotpAuthenticator",
    "TotpAuthenticatorInterface",
    "TotpAuthenticatorTwoFactorProvider",
    "TotpConfiguration",
    "TotpEnrollment",
    "TotpEnrollmentState",
    "provisioning_uri",
]
