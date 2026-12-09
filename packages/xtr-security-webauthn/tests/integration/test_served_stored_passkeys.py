"""Passkeys kept in a database, served: registered, signed in with and removed through it.

The fixture's application keeps them on the default connection, whose URL each
test points at a SQLite file of its own. A kernel of it creates the tables —
the very ones a revision would — and stores ada with a first passkey; the
application served then reads and writes them in units of its own.
"""

from __future__ import annotations

from contextlib import contextmanager
from typing import TYPE_CHECKING, Final, cast

import pytest
from advanced_alchemy.base import metadata_registry
from sqlalchemy.ext.asyncio import AsyncEngine
from sqlalchemy.orm import class_mapper
from sqlalchemy.orm.exc import UnmappedClassError
from xtr_dependency_injection import Kernel
from xtr_orm.bundle import OrmBundle

from tests.fixtures.stored_passkeys.config import BIND_KEY, URL_VARIABLE
from tests.support.records import a_user_entity
from tests.support.served_passkeys import (
    HANDLE,
    Stores,
    a_record_of,
    beside,
    json_of,
    registered,
    serving,
    signed_in,
)
from xtr_security_webauthn._base64url import base64url
from xtr_security_webauthn._endpoint_paths import LIST_PATH, REMOVE_PATH
from xtr_security_webauthn.bundle import WebauthnBundle
from xtr_security_webauthn.model.credential_record import CredentialRecord
from xtr_security_webauthn.model.user_entity import UserEntity
from xtr_security_webauthn.repository.credential_record_repository_interface import (
    CredentialRecordRepositoryInterface,
)
from xtr_security_webauthn.repository.public_key_credential_user_entity_repository_interface import (  # noqa: E501 -- a module path cannot wrap
    PublicKeyCredentialUserEntityRepositoryInterface,
)

if TYPE_CHECKING:
    from collections.abc import Generator
    from pathlib import Path

    from tests.support.virtual_authenticator import VirtualCredential

pytestmark = pytest.mark.anyio

_FIXTURE: Final = "tests.fixtures.stored_passkeys"


@contextmanager
def _unmapped() -> Generator[None]:
    """Take back, on the way out, the mapping the application's containers installed.

    The mapping lives on the shipped model classes, which the whole process
    shares; a test run builds many deployments, so it is let go of here.
    """
    try:
        yield
    finally:
        for model in (CredentialRecord, UserEntity):
            try:
                mapper = class_mapper(model)
            except UnmappedClassError:
                continue
            mapper.registry.dispose()


def _environ(tmp_path: Path) -> dict[str, str]:
    return {URL_VARIABLE: f"sqlite+aiosqlite:///{tmp_path / 'webauthn.sqlite'}"}


async def _seeded(tmp_path: Path, stores: Stores) -> VirtualCredential:
    """Create the tables in the file, and store ada with a first passkey; return it."""
    kernel = Kernel(
        _FIXTURE,
        env="test",
        debug=True,
        bundles={WebauthnBundle: {"all": True}, OrmBundle: {"all": True}},
        environ=_environ(tmp_path),
    )
    async with await kernel.boot() as booted:
        engine = await booted.container.get(AsyncEngine)
        async with engine.begin() as connection:
            await connection.run_sync(metadata_registry.get(BIND_KEY).create_all)
        entities = await booted.container.get(PublicKeyCredentialUserEntityRepositoryInterface)
        records = await booted.container.get(CredentialRecordRepositoryInterface)
        _, credential = stores.authenticator.create(bytes(32), HANDLE)
        assert await entities.save_user_entity(a_user_entity("ada", user_handle=HANDLE))
        await records.save_credential_record(a_record_of(credential))
    return credential


async def test_a_passkey_is_registered_signed_in_with_and_removed_through_the_database(
    tmp_path: Path,
) -> None:
    stores = Stores()
    with _unmapped():
        first = await _seeded(tmp_path, stores)
        async with (
            serving(
                stores,
                fixture=_FIXTURE,
                environ=_environ(tmp_path),
                bundles=(OrmBundle,),
                handed_over=False,
            ) as client,
            beside(client) as later,
        ):
            signed = await signed_in(client, stores, first)
            answer, made = await registered(client, stores, label="Laptop")
            again = await signed_in(later, stores, made)
            removed = await client.post(
                REMOVE_PATH, json={"credential_id": base64url(first.credential_id)}
            )
            listed = json_of(await later.get(LIST_PATH))

    assert signed.status_code == 200, signed.text
    assert answer.status_code == 201, answer.text
    assert again.status_code == 200, again.text
    assert removed.json() == {"status": "removed", "last_passkey": False}
    passkeys = cast("list[dict[str, object]]", listed["passkeys"])
    assert [(passkey["id"], passkey["label"], passkey["current"]) for passkey in passkeys] == [
        (base64url(made.credential_id), "Laptop", True)
    ]
