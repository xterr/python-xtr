"""``webauthn:credentials:list``: show the passkeys a user holds."""

from __future__ import annotations

from typing import TYPE_CHECKING, Annotated, Final, final

from xtr_console import Argument, ConsoleStyle, ExitCode, as_command, escape

from xtr_security_webauthn._base64url import base64url
from xtr_security_webauthn.repository.credential_record_repository_interface import (  # noqa: TC001 -- the container hydrates this constructor at runtime
    CredentialRecordRepositoryInterface,
)
from xtr_security_webauthn.repository.public_key_credential_user_entity_repository_interface import (  # noqa: E501, TC001 -- a module path cannot wrap; the container hydrates this constructor at runtime
    PublicKeyCredentialUserEntityRepositoryInterface,
)

from ._registry import WEBAUTHN_COMMANDS

if TYPE_CHECKING:
    from datetime import datetime

    from xtr_security_webauthn.model.credential_record_interface import CredentialRecordInterface

__all__ = ["ListCredentialsCommand"]

_COLUMNS: Final = ("Credential id", "Label", "Registered", "Last used", "Syncable", "Synced")
"""The columns of the listing, in order."""


@as_command("webauthn:credentials:list", registry=WEBAUTHN_COMMANDS)
@final
class ListCredentialsCommand:
    """Shows the passkeys a user holds in a realm.

    Each is shown by its credential id in full, base64url — what
    ``webauthn:credentials:remove`` takes — its label, when it was registered
    and last used, and whether it may be synced (backup eligible) and is
    (backed up). Never what the store keeps of its key: the public key, the
    counter and the attestation stay there.
    """

    __slots__ = ("_credential_record_repository", "_user_entity_repository")

    def __init__(
        self,
        user_entity_repository: PublicKeyCredentialUserEntityRepositoryInterface,
        credential_record_repository: CredentialRecordRepositoryInterface,
    ) -> None:
        """Read the users and their passkeys through these repositories."""
        self._user_entity_repository = user_entity_repository
        self._credential_record_repository = credential_record_repository

    async def __call__(
        self,
        io: ConsoleStyle,
        realm: Annotated[str, Argument(help="The realm the user's passkeys sign in to.")],
        user: Annotated[str, Argument(help="The identifier of the user whose passkeys to show.")],
    ) -> int:
        """Show the passkeys a user holds in a realm."""
        whose = f'"{escape(user)}" in the realm "{escape(realm)}"'
        entity = await self._user_entity_repository.find_one_by_user_identifier(realm, user)
        if entity is None:
            io.error(f"No passkey was ever registered for {whose}.")
            return ExitCode.FAILURE
        records = await self._credential_record_repository.find_all_for_user_entity(entity)
        if not records:
            io.note(f"{whose} holds no passkey.")
            return ExitCode.SUCCESS
        io.table(_COLUMNS, [_row(record) for record in records])

        return ExitCode.SUCCESS


def _row(record: CredentialRecordInterface) -> tuple[str, ...]:
    """Return what each column shows of ``record``, ready for a terminal."""
    return (
        base64url(record.get_credential_id()),
        escape(record.get_label()),
        _moment(record.get_created_at()),
        _moment(record.get_last_used_at()),
        _yes_or_no(record.is_backup_eligible()),
        _yes_or_no(record.is_backed_up()),
    )


def _moment(moment: datetime | None) -> str:
    """Return ``moment`` as the listing shows it, or ``never``."""
    return "never" if moment is None else moment.isoformat(timespec="seconds")


def _yes_or_no(flag: bool) -> str:
    """Return ``flag`` as the listing shows it."""
    return "yes" if flag else "no"
