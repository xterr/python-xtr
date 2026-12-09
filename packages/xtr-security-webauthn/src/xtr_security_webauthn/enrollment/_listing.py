"""A passkey as the passkey list shows it, and the data a page signals the browser."""

from __future__ import annotations

from typing import TYPE_CHECKING

from xtr_security_webauthn._base64url import base64url

if TYPE_CHECKING:
    from collections.abc import Sequence

    from xtr_security_webauthn.aaguid_name_provider_interface import AaguidNameProviderInterface
    from xtr_security_webauthn.model.credential_record_interface import CredentialRecordInterface
    from xtr_security_webauthn.public_key_credential_user_entity import (
        PublicKeyCredentialUserEntity,
    )

__all__ = ["listed_passkey", "signal_data"]


async def listed_passkey(
    record: CredentialRecordInterface,
    *,
    current: str | None,
    aaguid_name_provider: AaguidNameProviderInterface | None,
) -> dict[str, object]:
    """Return ``record`` as the list shows it: never its key, its count or its attestation.

    Args:
        record: The passkey's record.
        current: The id, base64url, of the passkey the sign-in used, if any.
        aaguid_name_provider: Names the authenticator's model, or ``None``
            to name none.
    """
    credential_id = base64url(record.get_credential_id())
    last_used_at = record.get_last_used_at()
    aaguid = record.get_aaguid()
    return {
        "id": credential_id,
        "label": record.get_label(),
        "created_at": record.get_created_at().isoformat(),
        "last_used_at": None if last_used_at is None else last_used_at.isoformat(),
        "aaguid": str(aaguid),
        "provider_name": (
            None if aaguid_name_provider is None else await aaguid_name_provider.name_of(aaguid)
        ),
        "syncable": record.is_backup_eligible(),
        "synced": record.is_backed_up(),
        "transports": [transport.value for transport in record.get_transports()],
        "current": credential_id == current,
    }


def signal_data(
    rp_id: str,
    user: PublicKeyCredentialUserEntity,
    records: Sequence[CredentialRecordInterface],
) -> dict[str, object]:
    """Return what a page hands the browser's signal calls about ``user``'s passkeys.

    The user's names are the ones the browser is told now, so a page signals
    the user's current details; the ids are every passkey still accepted, so
    a browser drops the ones removed.
    """
    return {
        "rp_id": rp_id,
        "user_id": base64url(user.id),
        "name": user.name,
        "display_name": user.display_name,
        "all_accepted_credential_ids": [
            base64url(record.get_credential_id()) for record in records
        ],
    }
