"""``webauthn:credentials:remove``: remove one passkey of a user, even their last."""

from __future__ import annotations

from typing import Annotated, final

from xtr_console import Argument, ConsoleStyle, ExitCode, as_command, escape

from xtr_security_webauthn._base64url import decoded_base64url
from xtr_security_webauthn.repository.credential_record_repository_interface import (  # noqa: TC001 -- the container hydrates this constructor at runtime
    CredentialRecordRepositoryInterface,
)
from xtr_security_webauthn.repository.public_key_credential_user_entity_repository_interface import (  # noqa: E501, TC001 -- a module path cannot wrap; the container hydrates this constructor at runtime
    PublicKeyCredentialUserEntityRepositoryInterface,
)

from ._registry import WEBAUTHN_COMMANDS

__all__ = ["RemoveCredentialCommand"]


@as_command("webauthn:credentials:remove", registry=WEBAUTHN_COMMANDS)
@final
class RemoveCredentialCommand:
    """Removes one passkey of a user, as an administrator does.

    The tool for a passkey lost or stolen. Unlike the user's own removal, it
    keeps no last way in: it removes the user's last passkey too, and warns
    that it did — a user who signs in no other way is then locked out until
    they are given a way back. Every session signed in with the passkey ends at
    its next request. No event is announced, so no notice is sent: tell the
    user yourself.
    """

    __slots__ = ("_credential_record_repository", "_user_entity_repository")

    def __init__(
        self,
        user_entity_repository: PublicKeyCredentialUserEntityRepositoryInterface,
        credential_record_repository: CredentialRecordRepositoryInterface,
    ) -> None:
        """Find the user and remove the passkey through these repositories."""
        self._user_entity_repository = user_entity_repository
        self._credential_record_repository = credential_record_repository

    async def __call__(
        self,
        io: ConsoleStyle,
        realm: Annotated[str, Argument(help="The realm the user's passkeys sign in to.")],
        user: Annotated[str, Argument(help="The identifier of the user holding the passkey.")],
        credential_id: Annotated[
            str, Argument(help="The passkey's credential id, base64url, as the listing shows it.")
        ],
    ) -> int:
        """Remove one passkey a user holds in a realm."""
        whose = f'"{escape(user)}" in the realm "{escape(realm)}"'
        entity = await self._user_entity_repository.find_one_by_user_identifier(realm, user)
        if entity is None:
            io.error(f"No passkey was ever registered for {whose}.")
            return ExitCode.FAILURE
        raw = decoded_base64url(credential_id)
        records = self._credential_record_repository
        held = await records.find_all_for_user_entity(entity)
        record = next((each for each in held if each.get_credential_id() == raw), None)
        if record is None or not await records.remove_credential_record(record):
            io.error(f'{whose} holds no passkey "{escape(credential_id)}".')
            return ExitCode.FAILURE
        if len(held) == 1:
            io.warning(
                f"That was the last passkey {whose} held: unless they sign in some other way, "
                "they can no longer sign in."
            )
        io.success(
            f'The passkey "{escape(credential_id)}" of {whose} is removed; every session it '
            "signed in ends at its next request."
        )

        return ExitCode.SUCCESS
