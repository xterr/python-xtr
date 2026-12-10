"""Forgetting every passkey a user holds, through the repositories that keep them."""

from __future__ import annotations

from typing import TYPE_CHECKING, final, override

from .credentials_revoker_interface import CredentialsRevokerInterface

if TYPE_CHECKING:
    from xtr_security_webauthn.repository.credential_record_repository_interface import (
        CredentialRecordRepositoryInterface,
    )
    from xtr_security_webauthn.repository.public_key_credential_user_entity_repository_interface import (  # noqa: E501 -- a module path cannot wrap
        PublicKeyCredentialUserEntityRepositoryInterface,
    )

__all__ = ["CredentialsRevoker"]


@final
class CredentialsRevoker(CredentialsRevokerInterface):
    """Forgets a user's passkeys, then the entity they sign in.

    Written against the repositories, so it works whatever keeps them — this
    process, a database, the application's own stores.

    Not one transaction: each repository forgets its part on its own. The
    order is what keeps an interruption safe — the passkeys go first, since
    they are what signs the user in, and the entity last: stopped halfway, a
    user keeps an entity no passkey points at, which a next registration reuses.
    """

    __slots__ = ("_credential_record_repository", "_user_entity_repository")

    def __init__(
        self,
        credential_record_repository: CredentialRecordRepositoryInterface,
        user_entity_repository: PublicKeyCredentialUserEntityRepositoryInterface,
    ) -> None:
        """Forget through the repositories the passkeys and the entities are kept in.

        Args:
            credential_record_repository: Where the passkeys are kept.
            user_entity_repository: Where the users they sign in are kept.
        """
        self._credential_record_repository = credential_record_repository
        self._user_entity_repository = user_entity_repository

    @override
    async def revoke_credentials_for_user(self, realm: str, user_identifier: str) -> None:
        """Forget every passkey ``user_identifier`` holds in ``realm``, and their entity."""
        user_entity = await self._user_entity_repository.find_one_by_user_identifier(
            realm, user_identifier
        )
        if user_entity is None:
            return
        records = self._credential_record_repository
        for record in await records.find_all_for_user_entity(user_entity):
            _ = await records.remove_credential_record(record)
        await self._user_entity_repository.remove_user_entity(user_entity)
