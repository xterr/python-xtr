"""The credential answers for the user the ceremony is about, and for no other."""

from __future__ import annotations

import hmac
from typing import TYPE_CHECKING, final

from xtr_security_webauthn.exception.invalid_user_handle_error import InvalidUserHandleError

if TYPE_CHECKING:
    from .ceremony_context import CeremonyContext

__all__ = ["CheckUserHandle"]


@final
class CheckUserHandle:
    """Refuses a credential answering for another user than the ceremony's.

    A sign-in started for a user — username-first — must use a credential of
    that user, and a user handle in the response, if any, must be theirs. A
    sign-in started for nobody — usernameless — learns its user from the
    response's user handle alone, which must be there and be the credential's.
    """

    __slots__ = ()

    def process(self, context: CeremonyContext) -> None:
        """Refuse a user handle that is not the credential's, or the one expected.

        Raises:
            InvalidUserHandleError: When it is another, or missing where
                nothing else names the user.
        """
        stored = context.stored_record().get_user_handle()
        sent = context.assertion_response().user_handle
        if context.user_handle is not None:
            if not hmac.compare_digest(stored, context.user_handle):
                raise InvalidUserHandleError("The credential is another user's.")
            if sent is not None and not hmac.compare_digest(stored, sent):
                raise InvalidUserHandleError("The response names another user.")
            return
        if sent is None or not hmac.compare_digest(stored, sent):
            raise InvalidUserHandleError("The response names no user, or another one.")
