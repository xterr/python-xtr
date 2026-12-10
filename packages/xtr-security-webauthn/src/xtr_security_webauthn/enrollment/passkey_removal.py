"""What came of a passkey's removal."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Literal, final

if TYPE_CHECKING:
    from xtr_security_webauthn.model.credential_record_interface import CredentialRecordInterface

__all__ = ["PasskeyRemoval"]


@final
@dataclass(frozen=True, slots=True)
class PasskeyRemoval:
    """What a removal did: the passkey removed, or why it was kept.

    Attributes:
        outcome: ``removed``; ``not_found`` — no passkey of the user carries
            the id, one answer for an id unknown and one of another user's;
            or ``last_sign_in_method`` — it was the user's last, and they
            have no other way in.
        record: The record removed, when one was.
        last_passkey: Whether the user holds no passkey now.
    """

    outcome: Literal["removed", "not_found", "last_sign_in_method"]
    record: CredentialRecordInterface | None = None
    last_passkey: bool = False
