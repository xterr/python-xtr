"""A passkey that became synced, or stopped being synced."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, final

from xtr_event_dispatcher_contracts import Event

if TYPE_CHECKING:
    from xtr_security_webauthn.model.credential_record_interface import CredentialRecordInterface

__all__ = ["BackupStatusChangedEvent"]


@final
@dataclass(frozen=True, slots=True)
class BackupStatusChangedEvent(Event):
    """Announces that a sign-in reported the passkey's backup state other than stored.

    A passkey the user's password manager synced since it was last used now
    lives on more than one device; an application telling users where their
    passkeys are, or weighing synced ones apart, hears it here. The record is
    as stored before the sign-in.

    Attributes:
        record: The record the sign-in was checked against.
        previous: Whether the passkey was synced before.
        current: Whether it is synced now.
    """

    record: CredentialRecordInterface
    previous: bool
    current: bool

    def get_record(self) -> CredentialRecordInterface:
        """Return the record the sign-in was checked against."""
        return self.record

    def get_previous(self) -> bool:
        """Return whether the passkey was synced before."""
        return self.previous

    def get_current(self) -> bool:
        """Return whether the passkey is synced now."""
        return self.current
