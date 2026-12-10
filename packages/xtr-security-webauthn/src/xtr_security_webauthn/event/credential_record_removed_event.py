"""A passkey a user removed."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, final

from xtr_event_dispatcher_contracts import Event

if TYPE_CHECKING:
    from xtr_security_core.user.user_interface import UserInterface

    from xtr_security_webauthn.model.credential_record_interface import CredentialRecordInterface

__all__ = ["CredentialRecordRemovedEvent"]


@final
@dataclass(frozen=True, slots=True)
class CredentialRecordRemovedEvent(Event):
    """Announces a passkey a signed-in user removed, once its record is gone.

    The family's factor-change event follows it; this one carries the record,
    and whether it was the user's last passkey.

    Attributes:
        user: The user who removed it.
        realm: The realm it signed in to.
        record: The record removed.
        last_passkey: Whether the user holds no passkey now.
    """

    user: UserInterface
    realm: str
    record: CredentialRecordInterface
    last_passkey: bool = False

    def get_user(self) -> UserInterface:
        """Return the user who removed the passkey."""
        return self.user

    def get_realm(self) -> str:
        """Return the realm the passkey signed in to."""
        return self.realm

    def get_record(self) -> CredentialRecordInterface:
        """Return the record removed."""
        return self.record

    def is_last_passkey(self) -> bool:
        """Tell whether the user holds no passkey now."""
        return self.last_passkey
