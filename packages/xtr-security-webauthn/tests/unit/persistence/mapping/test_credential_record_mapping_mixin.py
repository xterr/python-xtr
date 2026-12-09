"""The columns an application's own record class inherits."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest
from sqlalchemy.orm.exc import UnmappedClassError

from tests.support.app_models import AppBase, AppCredentialRecord
from tests.support.orm import CONNECTION, stored
from tests.support.records import AAGUID, EARLIER
from xtr_security_webauthn.persistence.mapping._fields import CREDENTIAL_RECORD
from xtr_security_webauthn.persistence.mapping.credential_record_mapping_mixin import (
    CredentialRecordMappingMixin,
)
from xtr_security_webauthn.persistence.mapping.driver import Driver
from xtr_security_webauthn.persistence.mapping.mapped_table import mapped_table
from xtr_security_webauthn.repository.orm.credential_record_repository import (
    CredentialRecordRepository,
)

if TYPE_CHECKING:
    from pathlib import Path


def test_the_mixin_has_no_table_of_its_own() -> None:
    with pytest.raises(UnmappedClassError):
        _ = mapped_table(CredentialRecordMappingMixin)


def test_it_declares_no_key_of_its_own() -> None:
    assert not hasattr(CredentialRecordMappingMixin, "_credential_id_digest")


def test_every_column_of_a_record_lands_on_the_class_it_is_mixed_into() -> None:
    assert set(CREDENTIAL_RECORD.values()) <= set(mapped_table(AppCredentialRecord).c.keys())


def test_the_applications_own_columns_are_left_beside_them() -> None:
    assert {"row", "device_name"} <= set(mapped_table(AppCredentialRecord).c.keys())


@pytest.mark.anyio
async def test_a_record_of_the_applications_class_round_trips(tmp_path: Path) -> None:
    driver = Driver(credential_record_class=AppCredentialRecord)
    async with stored(tmp_path, driver, AppBase.metadata) as database:
        scope_factory, connection_registry = await database.units()
        repository = CredentialRecordRepository(
            scope_factory, connection_registry, CONNECTION, AppCredentialRecord
        )
        record = AppCredentialRecord(
            b"\x0a" * 16, b"\x01" * 32, b"key", created_at=EARLIER, aaguid=AAGUID
        )
        await repository.save_credential_record(record)

        found = await repository.find_one_by_credential_id(b"\x0a" * 16)

        assert isinstance(found, AppCredentialRecord)
        assert found.get_aaguid() == AAGUID
        assert found.device_name is None
