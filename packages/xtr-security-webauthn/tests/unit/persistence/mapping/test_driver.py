"""The tables a stored deployment gets, and the shipped models mapped onto them."""

from __future__ import annotations

from contextlib import contextmanager
from typing import TYPE_CHECKING

import pytest
from sqlalchemy import MetaData
from sqlalchemy.orm import class_mapper
from sqlalchemy.orm.exc import UnmappedClassError
from xtr_orm import MappingDriverInterface

from tests.support.app_models import AppCredentialRecord, AppUserEntity
from xtr_security_webauthn.exception import InvalidConfigurationError
from xtr_security_webauthn.model.credential_record import CredentialRecord
from xtr_security_webauthn.model.user_entity import UserEntity
from xtr_security_webauthn.persistence.mapping.driver import Driver

if TYPE_CHECKING:
    from collections.abc import Generator


@contextmanager
def _loaded(driver: Driver, metadata: MetaData | None = None) -> Generator[MetaData]:
    definitions = metadata if metadata is not None else MetaData()
    _ = driver.load_metadata(definitions)
    try:
        yield definitions
    finally:
        driver._dispose()


def test_it_declares_the_mapping_driver_contract() -> None:
    assert isinstance(Driver(), MappingDriverInterface)


def test_both_tables_are_loaded_under_the_prefix() -> None:
    with _loaded(Driver("passkeys_")) as metadata:
        assert set(metadata.tables) == {"passkeys_credential_record", "passkeys_user_entity"}


def test_the_default_prefix_is_the_packages_own() -> None:
    with _loaded(Driver()) as metadata:
        assert set(metadata.tables) == {"webauthn_credential_record", "webauthn_user_entity"}


def test_both_shipped_models_are_mapped() -> None:
    with _loaded(Driver()) as metadata:
        assert (
            class_mapper(CredentialRecord).local_table
            is metadata.tables["webauthn_credential_record"]
        )
        assert class_mapper(UserEntity).local_table is metadata.tables["webauthn_user_entity"]


def test_the_names_loaded_are_the_ones_reported() -> None:
    driver = Driver()
    try:
        loaded = driver.load_metadata(MetaData())
    finally:
        driver._dispose()

    assert set(loaded) == {"webauthn_credential_record", "webauthn_user_entity"}


def test_loading_twice_adds_nothing_and_reports_nothing() -> None:
    driver = Driver()
    metadata = MetaData()
    try:
        _ = driver.load_metadata(metadata)
        again = driver.load_metadata(metadata)
    finally:
        driver._dispose()

    assert again == ()


def test_no_shipped_table_is_built_for_a_model_the_application_maps() -> None:
    driver = Driver(credential_record_class=AppCredentialRecord, user_entity_class=AppUserEntity)

    with _loaded(driver) as metadata:
        assert metadata.tables == {}


def test_a_shipped_class_the_application_replaced_is_left_unmapped() -> None:
    with (
        _loaded(Driver(credential_record_class=AppCredentialRecord)),
        pytest.raises(UnmappedClassError),
    ):
        _ = class_mapper(CredentialRecord)


def test_a_model_already_mapped_onto_another_table_is_refused_naming_both() -> None:
    first = Driver("first_")
    second = Driver("second_")
    try:
        _ = first.load_metadata(MetaData())
        with pytest.raises(InvalidConfigurationError, match=r"first_.*second_"):
            _ = second.load_metadata(MetaData())
    finally:
        second._dispose()
        first._dispose()


def test_disposing_unmaps_what_the_driver_mapped() -> None:
    driver = Driver()
    _ = driver.load_metadata(MetaData())

    driver._dispose()

    with pytest.raises(UnmappedClassError):
        _ = class_mapper(UserEntity)


def test_a_disposed_driver_can_be_loaded_again() -> None:
    driver = Driver()
    _ = driver.load_metadata(MetaData())
    driver._dispose()

    with _loaded(driver) as metadata:
        assert class_mapper(UserEntity).local_table is metadata.tables["webauthn_user_entity"]
