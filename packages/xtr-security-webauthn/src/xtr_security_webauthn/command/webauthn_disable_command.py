"""``webauthn:disable``: forget every passkey of a user, and the user."""

from __future__ import annotations

from typing import Annotated, final

from xtr_console import Argument, ConsoleStyle, ExitCode, as_command, escape

from xtr_security_webauthn._base64url import base64url
from xtr_security_webauthn.repository.public_key_credential_user_entity_repository_interface import (  # noqa: E501, TC001 -- a module path cannot wrap; the container hydrates this constructor at runtime
    PublicKeyCredentialUserEntityRepositoryInterface,
)
from xtr_security_webauthn.service.credentials_revoker_interface import (  # noqa: TC001 -- the container hydrates this constructor at runtime
    CredentialsRevokerInterface,
)

from ._registry import WEBAUTHN_COMMANDS

__all__ = ["WebauthnDisableCommand"]


@as_command("webauthn:disable", registry=WEBAUTHN_COMMANDS)
@final
class WebauthnDisableCommand:
    """Forgets every passkey of a user, then the user they were made for.

    What an operator runs for a user leaving passkeys behind. It goes through
    the revoker, so the passkeys go first and the user last. Once the user is
    gone, so is the user handle their passkeys were made for — and the Signal
    API, which tells the user's authenticators which passkeys still stand,
    needs that handle — so the handle is printed, with a warning, before the
    user is forgotten: an application that keeps it can still signal an empty
    list for it later.
    """

    __slots__ = ("_credentials_revoker", "_user_entity_repository")

    def __init__(
        self,
        user_entity_repository: PublicKeyCredentialUserEntityRepositoryInterface,
        credentials_revoker: CredentialsRevokerInterface,
    ) -> None:
        """Find the user through ``user_entity_repository``; forget through the revoker."""
        self._user_entity_repository = user_entity_repository
        self._credentials_revoker = credentials_revoker

    async def __call__(
        self,
        io: ConsoleStyle,
        realm: Annotated[str, Argument(help="The realm the user's passkeys sign in to.")],
        user: Annotated[str, Argument(help="The identifier of the user whose passkeys to forget.")],
    ) -> int:
        """Forget every passkey a user holds in a realm, and the user."""
        whose = f'"{escape(user)}" in the realm "{escape(realm)}"'
        entity = await self._user_entity_repository.find_one_by_user_identifier(realm, user)
        if entity is None:
            io.error(f"No passkey was ever registered for {whose}.")
            return ExitCode.FAILURE
        io.warning(
            f"Forgetting {whose} forgets the user handle their passkeys were made for, and the "
            "Signal API can then no longer tell their authenticators to drop them. Where the "
            "user can still reach a page, signal an empty list of accepted credentials first; "
            f"else keep the handle to signal later: {base64url(entity.get_user_handle())}"
        )
        await self._credentials_revoker.revoke_credentials_for_user(realm, user)
        io.success(f"Every passkey of {whose} is forgotten, and the user with them.")

        return ExitCode.SUCCESS
