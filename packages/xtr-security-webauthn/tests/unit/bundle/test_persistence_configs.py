"""The places a deployment can keep its passkeys."""

from __future__ import annotations

from dataclasses import replace

import pytest

from xtr_security_webauthn.bundle.persistence_configs import (
    CustomPersistenceConfig,
    InMemoryPersistenceConfig,
    OrmPersistenceConfig,
)
from xtr_security_webauthn.exception import InvalidConfigurationError
from xtr_security_webauthn.repository import in_memory


def test_a_database_is_the_default_connection_under_the_packages_prefix() -> None:
    config = OrmPersistenceConfig()

    assert (config.connection, config.table_prefix, config.type) == (
        "default",
        "webauthn_",
        "orm",
    )


def test_a_connection_naming_nothing_is_refused() -> None:
    with pytest.raises(InvalidConfigurationError, match=r"persistence\.connection"):
        _ = OrmPersistenceConfig(connection="")


def test_this_process_is_told_apart_by_its_type() -> None:
    assert InMemoryPersistenceConfig().type == "in_memory"


def test_an_applications_own_stores_are_each_optional() -> None:
    config = CustomPersistenceConfig()

    assert config.credential_record_repository is None
    assert config.user_entity_repository is None
    assert config.credentials_revoker is None
    assert config.type == "custom"


def test_a_store_named_by_a_class_is_kept() -> None:
    store = in_memory.CredentialRecordRepository

    config = CustomPersistenceConfig(credential_record_repository=store)

    assert config.credential_record_repository is store


@pytest.mark.parametrize(
    "setting", ["credential_record_repository", "user_entity_repository", "credentials_revoker"]
)
def test_a_store_named_by_something_other_than_a_class_is_refused_naming_it(setting: str) -> None:
    with pytest.raises(InvalidConfigurationError, match=rf"persistence\.{setting}"):
        _ = replace(CustomPersistenceConfig(), **{setting: "not a class"})
