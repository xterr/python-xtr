"""The passkeys a username-first sign-in offers: the user's own, or decoys."""

from __future__ import annotations

import datetime
from typing import TYPE_CHECKING, Final, final

from xtr_security_webauthn._placeholders import PLACEHOLDER_USER_HANDLE

if TYPE_CHECKING:
    from xtr_dependency_injection import ServiceLocator

    from xtr_security_webauthn.fake_credential.fake_credential_generator_interface import (
        FakeCredentialGeneratorInterface,
    )
    from xtr_security_webauthn.model.user_entity_interface import UserEntityInterface
    from xtr_security_webauthn.public_key_credential_descriptor import (
        PublicKeyCredentialDescriptor,
    )
    from xtr_security_webauthn.public_key_credential_user_entity import (
        PublicKeyCredentialUserEntity,
    )
    from xtr_security_webauthn.repository.credential_record_repository_interface import (
        CredentialRecordRepositoryInterface,
    )
    from xtr_security_webauthn.repository.public_key_credential_user_entity_repository_interface import (  # noqa: E501 -- a module path cannot wrap
        PublicKeyCredentialUserEntityRepositoryInterface,
    )

__all__ = ["OfferedCredentials"]

_NO_INSTANT: Final = datetime.datetime.min.replace(tzinfo=datetime.UTC)


@final
class _NoUser:
    """The user a username no entity carries is looked up as: the placeholder no user holds.

    Its passkeys are asked for all the same, so a username the store does not
    know costs the lookups a known one does.
    """

    __slots__ = ("_user_identifier",)

    def __init__(self, user_identifier: str) -> None:
        self._user_identifier = user_identifier

    def get_user_handle(self) -> bytes:
        return PLACEHOLDER_USER_HANDLE

    def get_realm(self) -> str:
        return ""

    def get_user_identifier(self) -> str:
        return self._user_identifier

    def get_display_name(self) -> str:
        return self._user_identifier

    def get_created_at(self) -> datetime.datetime:
        return _NO_INSTANT

    def to_public_key_credential_user_entity(self) -> PublicKeyCredentialUserEntity:
        """Refuse: no user carries the placeholder, on the wire or anywhere.

        Raises:
            LookupError: Always.
        """
        raise LookupError("The placeholder stands for no user, and is never told a browser.")


@final
class OfferedCredentials:
    """Finds the passkeys a username-first sign-in offers for a username: the user's, or decoys.

    One path for every username the store holds no passkey for — a user
    unknown here, one who signs in with a password alone, one whose passkeys
    were all removed: the same two lookups, and decoys the same shape as a
    user's passkeys, stable per username. The user provider is never asked:
    whether a username names a user at all stays the provider's to tell, and
    the answer tells nothing of it.
    """

    __slots__ = ("_credential_records", "_fake_credentials", "_user_entities")

    def __init__(
        self,
        user_entities: ServiceLocator[PublicKeyCredentialUserEntityRepositoryInterface],
        credential_records: ServiceLocator[CredentialRecordRepositoryInterface],
        fake_credentials: ServiceLocator[FakeCredentialGeneratorInterface],
    ) -> None:
        """Look usernames up in the stores, and make decoys with the generator, each when used.

        Args:
            user_entities: Where the users passkeys sign in are kept.
            credential_records: Where the passkeys are kept.
            fake_credentials: What makes a username's decoys.
        """
        self._user_entities = user_entities
        self._credential_records = credential_records
        self._fake_credentials = fake_credentials

    async def offered(
        self, realm: str, user_identifier: str
    ) -> tuple[tuple[PublicKeyCredentialDescriptor, ...], UserEntityInterface | None]:
        """Return the passkeys offered for ``user_identifier`` in ``realm``, and whose they are.

        Returns:
            The user's passkeys and the user, when the user holds any here;
            otherwise the username's decoys and ``None``: they are no one's.

        Raises:
            InvalidConfigurationError: When no usable decoy secret is
                configured — asked before any lookup, so a username holding
                passkeys and one holding none fail alike.
        """
        (await self._fake_credentials.get(None)).check_secret()
        entities = await self._user_entities.get(None)
        records = await self._credential_records.get(None)
        entity = await entities.find_one_by_user_identifier(realm, user_identifier)
        held = await records.find_all_for_user_entity(
            entity if entity is not None else _NoUser(user_identifier)
        )
        if held and entity is not None:
            return tuple(record.to_public_key_credential_descriptor() for record in held), entity
        decoys = (await self._fake_credentials.get(None)).generate(user_identifier)
        return tuple(decoys), None
