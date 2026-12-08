"""What every user of the step's codes shares: how one is typed, where it goes, what came of it.

A user may type dashes and spaces between the characters of a code, an emailed
one or a backup code alike, and each is weighed without them. A sign-in code is
sent to a confirmed address alone — one begun and never proven starts no second
step and is sent none — and whatever asks for a code answers the same four ways:
sent, held back for so many seconds, refused by the mailer, or no address to
send one to.
"""

from __future__ import annotations

import re
from typing import TYPE_CHECKING, Final

from xtr_security_two_factor.exception.auth_code_not_sent_error import AuthCodeNotSentError

from .email_resend_result import EmailResendResult

if TYPE_CHECKING:
    from xtr_security_core.user.user_interface import UserInterface

    from xtr_security_two_factor.model.email_credential_interface import EmailCredentialInterface
    from xtr_security_two_factor.repository.email_credential_repository_interface import (
        EmailCredentialRepositoryInterface,
    )

    from .code_generator_interface import CodeGeneratorInterface

__all__ = ["confirmed_credential", "normalised_code", "resend_result_of"]

_SEPARATORS: Final = re.compile(r"[\s-]+")
"""What a user may type between the characters of a code: dashes and any kind of space."""


def normalised_code(typed: str) -> str:
    """Return the code ``typed`` without the dashes and spaces typed between its characters."""
    return _SEPARATORS.sub("", typed)


async def confirmed_credential(
    email_credential_repository: EmailCredentialRepositoryInterface,
    realm: str,
    user_identifier: str,
) -> EmailCredentialInterface | None:
    """Return the address ``user_identifier`` confirmed in ``realm``; ``None`` without one."""
    credential = await email_credential_repository.find(realm, user_identifier)
    return credential if credential is not None and credential.is_confirmed() else None


async def resend_result_of(
    code_generator: CodeGeneratorInterface,
    user: UserInterface,
    credential: EmailCredentialInterface | None,
    purpose: str,
) -> EmailResendResult:
    """Send ``user`` a code for ``purpose`` at ``credential``, and say what came of it."""
    if credential is None:
        return EmailResendResult(sent=False)
    try:
        waited = await code_generator.generate_and_send(user, credential, purpose)
    except AuthCodeNotSentError:
        return EmailResendResult(sent=False, send_failed=True)
    return EmailResendResult(sent=waited == 0, retry_after=waited)
