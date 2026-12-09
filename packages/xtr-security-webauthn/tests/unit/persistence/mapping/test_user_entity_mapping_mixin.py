"""The columns an application's own user entity class inherits."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest
from sqlalchemy.orm.exc import UnmappedClassError

from tests.support.app_models import AppBase, AppUserEntity
from tests.support.orm import CONNECTION, stored
from tests.support.records import EARLIER, HANDLE
from xtr_security_webauthn.persistence.mapping._fields import USER_ENTITY
from xtr_security_webauthn.persistence.mapping.driver import Driver
from xtr_security_webauthn.persistence.mapping.mapped_table import mapped_table
from xtr_security_webauthn.persistence.mapping.user_entity_mapping_mixin import (
    UserEntityMappingMixin,
)
from xtr_security_webauthn.repository.orm.public_key_credential_user_entity_repository import (
    PublicKeyCredentialUserEntityRepository,
)

if TYPE_CHECKING:
    from pathlib import Path


def test_the_mixin_has_no_table_of_its_own() -> None:
    with pytest.raises(UnmappedClassError):
        _ = mapped_table(UserEntityMappingMixin)


def test_it_declares_no_key_of_its_own() -> None:
    assert not hasattr(UserEntityMappingMixin, "_user_handle")


def test_every_column_of_an_entity_lands_on_the_class_it_is_mixed_into() -> None:
    assert set(USER_ENTITY.values()) <= set(mapped_table(AppUserEntity).c.keys())


@pytest.mark.anyio
async def test_an_entity_of_the_applications_class_round_trips(tmp_path: Path) -> None:
    driver = Driver(user_entity_class=AppUserEntity)
    async with stored(tmp_path, driver, AppBase.metadata) as database:
        scope_factory, connection_registry = await database.units()
        repository = PublicKeyCredentialUserEntityRepository(
            scope_factory, connection_registry, CONNECTION, AppUserEntity
        )
        assert await repository.save_user_entity(
            AppUserEntity(HANDLE, "default", "ada", display_name="Ada", created_at=EARLIER)
        )

        found = await repository.find_one_by_user_handle(HANDLE)

        assert isinstance(found, AppUserEntity)
        assert found.get_user_identifier() == "ada"
        assert found.locale is None
