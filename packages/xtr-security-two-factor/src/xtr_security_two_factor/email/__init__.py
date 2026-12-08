"""Codes sent by email as a second factor.

:class:`EmailTwoFactorProvider` is the provider, ``email``: it asks a user who
confirmed an address for a code sent to it. :class:`CodeGenerator`
(:class:`CodeGeneratorInterface`) makes every code the step emails, keeps it
as the keyed hash :class:`EmailCodeHasher` makes, counts it under the limits
:class:`EmailSendLimiter` keeps, and hands it to an
:class:`AuthCodeMailerInterface` — the one shipped, sending through xtr-mailer,
lives in :mod:`xtr_security_two_factor.email.mailer`, which needs the
``mailer`` extra.

:class:`EmailCodeResender` sends a pending sign-in's code again on the user's
asking, answering with an :class:`EmailResendResult`.
:class:`EmailEnrollment` enrols a user's address: begun, sent a code, confirmed
with it, and removed.
"""

from __future__ import annotations

from .auth_code_mailer_interface import AuthCodeMailerInterface
from .code_generator import CodeGenerator
from .code_generator_interface import CodeGeneratorInterface
from .email_code_hasher import EmailCodeHasher
from .email_code_resender import EmailCodeResender
from .email_enrollment import EmailEnrollment
from .email_resend_result import EmailResendResult
from .email_send_limiter import EmailSendLimiter
from .email_two_factor_provider import EmailTwoFactorProvider

__all__ = [
    "AuthCodeMailerInterface",
    "CodeGenerator",
    "CodeGeneratorInterface",
    "EmailCodeHasher",
    "EmailCodeResender",
    "EmailEnrollment",
    "EmailResendResult",
    "EmailSendLimiter",
    "EmailTwoFactorProvider",
]
