"""The passkeys a username-first sign-in offers: the user's own, or decoys."""

from __future__ import annotations

from typing import TYPE_CHECKING, cast, final

import pytest

from tests.support.locators import OneServiceLocator
from tests.support.records import (
    CREDENTIAL_ID,
    HANDLE,
    OTHER_HANDLE,
    a_credential_record,
    a_user_entity,
)
from xtr_security_webauthn._placeholders import PLACEHOLDER_USER_HANDLE
from xtr_security_webauthn.exception import InvalidConfigurationError
from xtr_security_webauthn.fake_credential.simple_fake_credential_generator import (
    SimpleFakeCredentialGenerator,
)
from xtr_security_webauthn.firewall._offered_credentials import OfferedCredentials
from xtr_security_webauthn.repository import in_memory

if TYPE_CHECKING:
    from collections.abc import Sequence

    from xtr_security_webauthn.fake_credential.fake_credential_generator_interface import (
        FakeCredentialGeneratorInterface,
    )
    from xtr_security_webauthn.model.credential_record_interface import CredentialRecordInterface
    from xtr_security_webauthn.model.user_entity_interface import UserEntityInterface
    from xtr_security_webauthn.repository.credential_record_repository_interface import (
        CredentialRecordRepositoryInterface,
    )
    from xtr_security_webauthn.repository.public_key_credential_user_entity_repository_interface import (  # noqa: E501 -- a module path cannot wrap
        PublicKeyCredentialUserEntityRepositoryInterface,
    )

pytestmark = pytest.mark.anyio

_SECRET = "a-decoy-secret-long-enough-for-an-hmac-key-0123456789"


@final
class _Recording:
    """The stores, recording every lookup made of them, in order."""

    def __init__(self) -> None:
        self.entities = in_memory.PublicKeyCredentialUserEntityRepository()
        self.records = in_memory.CredentialRecordRepository()
        self.calls: list[tuple[str, object]] = []

    async def find_one_by_user_identifier(
        self, realm: str, user_identifier: str
    ) -> UserEntityInterface | None:
        self.calls.append(("user", (realm, user_identifier)))
        return await self.entities.find_one_by_user_identifier(realm, user_identifier)

    async def find_all_for_user_entity(
        self, user_entity: UserEntityInterface
    ) -> Sequence[CredentialRecordInterface]:
        self.calls.append(("records", user_entity.get_user_handle()))
        return await self.records.find_all_for_user_entity(user_entity)

    def offered(self, fake: FakeCredentialGeneratorInterface | None = None) -> OfferedCredentials:
        stores = cast("object", self)
        entities = cast("PublicKeyCredentialUserEntityRepositoryInterface", stores)
        records = cast("CredentialRecordRepositoryInterface", stores)
        generator = fake if fake is not None else SimpleFakeCredentialGenerator(_SECRET)
        return OfferedCredentials(
            OneServiceLocator(entities).as_locator(),
            OneServiceLocator(records).as_locator(),
            OneServiceLocator(generator).as_locator(),
        )


async def test_a_user_holding_passkeys_is_offered_them_and_named() -> None:
    stores = _Recording()
    entity = a_user_entity()
    assert await stores.entities.save_user_entity(entity)
    await stores.records.save_credential_record(a_credential_record())

    descriptors, owner = await stores.offered().offered("default", "ada")

    assert [descriptor.id for descriptor in descriptors] == [CREDENTIAL_ID]
    assert owner == entity
    assert stores.calls == [("user", ("default", "ada")), ("records", HANDLE)]


async def test_a_user_unknown_here_is_offered_decoys_after_the_same_two_lookups() -> None:
    stores = _Recording()

    descriptors, owner = await stores.offered().offered("default", "nobody")

    assert tuple(descriptors) == tuple(SimpleFakeCredentialGenerator(_SECRET).generate("nobody"))
    assert owner is None
    assert stores.calls == [("user", ("default", "nobody")), ("records", PLACEHOLDER_USER_HANDLE)]


async def test_a_user_whose_passkeys_were_all_removed_is_offered_decoys_too() -> None:
    stores = _Recording()
    assert await stores.entities.save_user_entity(a_user_entity(user_handle=OTHER_HANDLE))

    descriptors, owner = await stores.offered().offered("default", "ada")

    assert tuple(descriptors) == tuple(SimpleFakeCredentialGenerator(_SECRET).generate("ada"))
    assert owner is None
    assert stores.calls == [("user", ("default", "ada")), ("records", OTHER_HANDLE)]


async def test_a_user_of_another_realm_is_unknown_here() -> None:
    stores = _Recording()
    assert await stores.entities.save_user_entity(a_user_entity(realm="staff"))
    await stores.records.save_credential_record(a_credential_record())

    descriptors, owner = await stores.offered().offered("default", "ada")

    assert CREDENTIAL_ID not in [descriptor.id for descriptor in descriptors]
    assert owner is None


@pytest.mark.parametrize("secret", [None, "x" * 31], ids=["missing", "short"])
@pytest.mark.parametrize("holds_passkeys", [True, False], ids=["holds-passkeys", "holds-none"])
async def test_an_unusable_decoy_secret_refuses_before_any_lookup_alike(
    secret: str | None, holds_passkeys: bool
) -> None:
    stores = _Recording()
    if holds_passkeys:
        assert await stores.entities.save_user_entity(a_user_entity())
        await stores.records.save_credential_record(a_credential_record())

    with pytest.raises(InvalidConfigurationError, match="fake_credentials_secret"):
        _ = await stores.offered(SimpleFakeCredentialGenerator(secret)).offered("default", "ada")

    assert stores.calls == []
