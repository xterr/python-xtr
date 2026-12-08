"""Where each route of the step lives by default, and what it is called.

Two things read these: the route loaders, which contribute each route at its
default path under its name, and an application building a URL to one by name.
A page finds a route by the endpoint it calls instead — an identity no move or
rename in a routes file changes — so what it links to is always what is served.
"""

from __future__ import annotations

from types import MappingProxyType
from typing import TYPE_CHECKING, Final

if TYPE_CHECKING:
    from collections.abc import Mapping

__all__ = [
    "BACKUP_CODES_PATH",
    "EMAIL_BEGIN_PATH",
    "EMAIL_CONFIRM_PATH",
    "EMAIL_ENROLLMENT_RESEND_PATH",
    "EMAIL_REMOVE_PATH",
    "EMAIL_RESEND_PATH",
    "ENROLLMENT_STATUS_PATH",
    "ROUTE_NAMES",
    "TOTP_BEGIN_PATH",
    "TOTP_CONFIRM_PATH",
    "TOTP_REMOVE_PATH",
]

#: Where a pending sign-in asks for its emailed code again.
EMAIL_RESEND_PATH: Final = "/2fa/email/resend"

#: Where a signed-in user reads which factors they hold: beside the enrolment page an
#: application renders at ``/account/two-factor``, never at it.
ENROLLMENT_STATUS_PATH: Final = "/account/two-factor/status"

#: Where an authenticator app's enrolment begins.
TOTP_BEGIN_PATH: Final = "/account/two-factor/totp"

#: Where it is confirmed with a first code.
TOTP_CONFIRM_PATH: Final = "/account/two-factor/totp/confirm"

#: Where the app is removed.
TOTP_REMOVE_PATH: Final = "/account/two-factor/totp/remove"

#: Where a fresh set of backup codes is issued.
BACKUP_CODES_PATH: Final = "/account/two-factor/backup-codes"

#: Where an email address's enrolment begins.
EMAIL_BEGIN_PATH: Final = "/account/two-factor/email"

#: Where it is confirmed with the code sent there.
EMAIL_CONFIRM_PATH: Final = "/account/two-factor/email/confirm"

#: Where that code is sent again.
EMAIL_ENROLLMENT_RESEND_PATH: Final = "/account/two-factor/email/resend"

#: Where the address is removed.
EMAIL_REMOVE_PATH: Final = "/account/two-factor/email/remove"

#: What each route is called, so an application can build a URL to one.
#: Read-only: several modules read it and none owns it, so none may change what
#: the others see.
ROUTE_NAMES: Final[Mapping[str, str]] = MappingProxyType(
    {
        EMAIL_RESEND_PATH: "two_factor_email_resend",
        ENROLLMENT_STATUS_PATH: "two_factor_enrollment_status",
        TOTP_BEGIN_PATH: "two_factor_totp_begin",
        TOTP_CONFIRM_PATH: "two_factor_totp_confirm",
        TOTP_REMOVE_PATH: "two_factor_totp_remove",
        BACKUP_CODES_PATH: "two_factor_backup_codes_generate",
        EMAIL_BEGIN_PATH: "two_factor_email_begin",
        EMAIL_CONFIRM_PATH: "two_factor_email_confirm",
        EMAIL_ENROLLMENT_RESEND_PATH: "two_factor_email_enrollment_resend",
        EMAIL_REMOVE_PATH: "two_factor_email_remove",
    },
)
