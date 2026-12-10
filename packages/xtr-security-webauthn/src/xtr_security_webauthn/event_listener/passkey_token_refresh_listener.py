"""Signing a session out once the passkey it signed in with is removed."""

from __future__ import annotations

import hmac
from typing import TYPE_CHECKING, final

from xtr_security_core.exception import BadCredentialsError
from xtr_security_http.util import decoded_base64url

from xtr_security_webauthn._masked import masked
from xtr_security_webauthn.authentication.token.webauthn_token_attributes import (
    WebauthnTokenAttributes,
)

if TYPE_CHECKING:
    from xtr_dependency_injection import ServiceLocator
    from xtr_security_http.event.check_refreshed_user_event import CheckRefreshedUserEvent

    from xtr_security_webauthn.repository.credential_record_repository_interface import (
        CredentialRecordRepositoryInterface,
    )

__all__ = ["PasskeyTokenRefreshListener"]


@final
class PasskeyTokenRefreshListener:
    """Signs out, at its next request, a session whose passkey was removed.

    On every request of a stateful firewall the session's token is refreshed,
    and its user reloaded; a token a passkey signed in carries the passkey's
    id, which is looked up then, by its indexed key. A passkey removed —
    from another session, by the user or an administrator — makes the
    refresh read as another user, so the firewall signs the session out. The
    record found must still belong to the user the token names: an id
    re-registered under another handle does not keep the session alive. A
    token no passkey signed in is left as it was, and a verdict another
    listener gave is never cleared.

    It fails closed: a lookup that raises — the store unreachable, a store
    left unconfigured — is never caught, and the request ends in that error
    rather than going on signed in. The store is reached through a locator,
    so a firewall's other requests are served whatever it would refuse.

    A remembered sign-in carries no passkey's id, and so is not ended here:
    it names the user, not the passkey.

    A plain callable, registered on the dispatcher the refresh is announced on —
    the main one.
    """

    __slots__ = ("_credential_records",)

    def __init__(
        self, credential_records: ServiceLocator[CredentialRecordRepositoryInterface]
    ) -> None:
        """Look passkeys up in the store ``credential_records`` holds.

        Args:
            credential_records: Where the passkeys are kept.
        """
        self._credential_records = credential_records

    async def __call__(self, event: CheckRefreshedUserEvent) -> None:
        """Sign the session out when the passkey its token names is no longer held."""
        token = event.get_token()
        if not token.has_attribute(WebauthnTokenAttributes.CREDENTIAL_ID):
            return
        encoded = token.get_attribute(WebauthnTokenAttributes.CREDENTIAL_ID)
        credential_id = decoded_base64url(encoded) if isinstance(encoded, str) else None
        handle = (
            token.get_attribute(WebauthnTokenAttributes.USER_HANDLE)
            if token.has_attribute(WebauthnTokenAttributes.USER_HANDLE)
            else None
        )
        user_handle = decoded_base64url(handle) if isinstance(handle, str) else None
        if credential_id is not None and user_handle is not None:
            records = await self._credential_records.get(None)
            record = await records.find_one_by_credential_id(credential_id)
            if record is not None and hmac.compare_digest(record.get_user_handle(), user_handle):
                return
        shown = "an unreadable id" if credential_id is None else masked(credential_id)
        event.set_user_changed(
            True,  # noqa: FBT003 -- the event's own verdict setter takes a positional flag
            BadCredentialsError(f"The passkey {shown} this session signed in with was removed."),
        )
