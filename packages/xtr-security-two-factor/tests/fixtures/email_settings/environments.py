"""The environments the fixture is built in, each changing one thing, and what they read."""

from __future__ import annotations

from typing import Final

__all__ = [
    "DIFFERING_CONTEXT_ENV",
    "EMAIL_ENV",
    "ENROLLMENT_ENV",
    "LEAVING_OUT_OTP_ENV",
    "OWN_MAILER_ENV",
    "SECRET_VARIABLE",
    "SENDER",
    "SHARED_SECRET_ENV",
    "TRANSLATED_ENV",
    "UNTHROTTLED_ENV",
    "WITHOUT_MAILER_ENV",
    "WITHOUT_STORAGE_ENV",
]

#: Codes sent by email, through the mailer bundle.
EMAIL_ENV: Final = "email"

#: Codes sent by email, the mailer bundle not listed.
WITHOUT_MAILER_ENV: Final = "without_mailer"

#: Codes sent through the application's own mailer, the mailer bundle not listed.
OWN_MAILER_ENV: Final = "own_mailer"

#: The email secret is the encryption key too.
SHARED_SECRET_ENV: Final = "shared_secret"

#: A firewall's second step counts no code submitted.
UNTHROTTLED_ENV: Final = "unthrottled"

#: No storage to count the codes sent in.
WITHOUT_STORAGE_ENV: Final = "without_storage"

#: The translation bundle is listed: the emails are translated.
TRANSLATED_ENV: Final = "translated"

#: The step's own enrolment routes serve, as they ask: a recent second factor.
ENROLLMENT_ENV: Final = "enrollment"

#: The methods a second factor is proven by are named, the one codes by email record left out.
LEAVING_OUT_OTP_ENV: Final = "leaving_out_otp"

#: Two firewalls share a security context, their steps holding a sign-in pending for
#: different times.
DIFFERING_CONTEXT_ENV: Final = "differing_context"

#: The variable the email secret is read from.
SECRET_VARIABLE: Final = "TWO_FACTOR_EMAIL_SECRET"

#: The address the codes are sent from.
SENDER: Final = "shop@example.com"
