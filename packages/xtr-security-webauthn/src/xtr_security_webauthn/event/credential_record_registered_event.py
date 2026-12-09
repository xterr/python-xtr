"""A passkey registered for a user."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, final

from xtr_event_dispatcher_contracts import Event

if TYPE_CHECKING:
    from xtr_security_core.user.user_interface import UserInterface

    from xtr_security_webauthn.model.credential_record_interface import CredentialRecordInterface

__all__ = ["CredentialRecordRegisteredEvent"]


@final
@dataclass(frozen=True, slots=True)
class CredentialRecordRegisteredEvent(Event):
    """Announces a passkey a signed-in user registered, once its record is stored.

    The family's factor-change event follows it, for whoever tells users of a
    change to what protects their account; this one carries the record.

    Attributes:
        user: The user who registered it.
        realm: The realm it signs in to.
        record: The record stored.
    """

    user: UserInterface
    realm: str
    record: CredentialRecordInterface

    def get_user(self) -> UserInterface:
        """Return the user who registered the passkey."""
        return self.user

    def get_realm(self) -> str:
        """Return the realm the passkey signs in to."""
        return self.realm

    def get_record(self) -> CredentialRecordInterface:
        """Return the record stored."""
        return self.record
