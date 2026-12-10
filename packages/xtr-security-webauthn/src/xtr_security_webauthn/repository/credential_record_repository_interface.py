"""Where credential records are read and written, each write one conditional statement."""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol, runtime_checkable

if TYPE_CHECKING:
    from collections.abc import Sequence
    from datetime import datetime

    from xtr_security_webauthn.model.credential_record_interface import CredentialRecordInterface
    from xtr_security_webauthn.model.user_entity_interface import UserEntityInterface

__all__ = ["CredentialRecordRepositoryInterface"]


@runtime_checkable
class CredentialRecordRepositoryInterface(Protocol):
    """Reads and writes the passkeys users registered.

    Two requests can race over one record: the same assertion posted twice,
    a rename while the passkey signs in, a registration replaying one id. So
    every write is one statement that changes the record only where what it
    was decided on still holds, and reports whether it changed anything —
    never a read, a check and a save, which both racers would pass. A write
    never saves the whole record either: a rename that did would undo the
    sign-in counted beside it.

    When a write wins, the record handed in learns the change too.
    """

    async def find_one_by_credential_id(
        self, credential_id: bytes
    ) -> CredentialRecordInterface | None:
        """Return the record of ``credential_id``, or ``None``."""
        ...

    async def find_all_for_user_entity(
        self, user_entity: UserEntityInterface
    ) -> Sequence[CredentialRecordInterface]:
        """Return every record of the user ``user_entity`` names, oldest first.

        Read by the entity's handle alone, so an entity carrying the
        placeholder handle is asked about as any other, and finds nothing.
        """
        ...

    async def save_credential_record(self, record: CredentialRecordInterface) -> None:
        """Store ``record``, new: one insert.

        Raises:
            CredentialAlreadyRegisteredError: When a record holds its
                credential id already, whichever user it signs in; of two
                registrations racing with one id, one is stored.
        """
        ...

    async def record_usage(  # noqa: PLR0913 -- one parameter per value a sign-in changes
        self,
        record: CredentialRecordInterface,
        *,
        expected_usage_count: int,
        challenge_digest: str,
        sign_count: int,
        backup_state: bool,
        uv_initialized: bool,
        used_at: datetime,
    ) -> bool:
        """Record one accepted sign-in of ``record``, in one step.

        Compared on the use count, which every accepted sign-in changes — not
        on the signature counter, which most passkeys leave at zero, nor on
        the instant, which a frozen clock repeats — and refused for the
        challenge accepted last, so an assertion replayed against a restored
        session is refused though it reads the current count.

        Returns:
            Whether this call recorded it: ``True`` when the stored record
            still held ``expected_usage_count`` uses and another last
            challenge, ``False`` when another sign-in was counted first, the
            challenge is the one accepted last, or the record is gone.
        """
        ...

    async def update_label(self, record: CredentialRecordInterface, label: str) -> bool:
        """Give ``record`` the label ``label``, composed and trimmed, changing nothing else.

        Returns:
            Whether the record was renamed: ``False`` when no record of its
            credential id is held under its user handle.

        Raises:
            InvalidDataError: When ``label`` breaks the label rules.
        """
        ...

    async def remove_credential_record(self, record: CredentialRecordInterface) -> bool:
        """Forget ``record``.

        Returns:
            Whether it was forgotten: ``False`` when no record of its
            credential id is held under its user handle — gone already.
        """
        ...
