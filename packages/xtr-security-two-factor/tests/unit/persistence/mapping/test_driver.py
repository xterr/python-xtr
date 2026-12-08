"""What the driver builds and what it maps, for each shape of deployment."""

from __future__ import annotations

from contextlib import contextmanager
from typing import TYPE_CHECKING

import pytest
from sqlalchemy import MetaData
from sqlalchemy.orm import class_mapper
from sqlalchemy.orm.exc import UnmappedClassError
from xtr_orm import MappingDriverInterface

from tests.support.app_models import (
    AppBackupCode,
    AppBase,
    AppEmailAuthCode,
    AppEmailCredential,
    AppTotpCredential,
    AppTrustedDevice,
)
from tests.support.orm import orm_driver
from xtr_security_two_factor.exception import InvalidArgumentError
from xtr_security_two_factor.model.backup_code import BackupCode
from xtr_security_two_factor.model.email_auth_code import EmailAuthCode
from xtr_security_two_factor.model.email_credential import EmailCredential
from xtr_security_two_factor.model.totp_credential import TotpCredential
from xtr_security_two_factor.model.trusted_device import TrustedDevice
from xtr_security_two_factor.persistence.mapping.driver import Driver

if TYPE_CHECKING:
    from collections.abc import Generator


@contextmanager
def _loaded(driver: Driver, metadata: MetaData | None = None) -> Generator[MetaData]:
    """Load ``driver`` into definitions, then unmap what it mapped.

    The mapping lives on the model classes, which the process shares, so a
    test that left it behind would decide what the next one is mapped against.
    """
    definitions = metadata if metadata is not None else MetaData()
    _ = driver.load_metadata(definitions)
    try:
        yield definitions
    finally:
        driver._dispose()


def test_it_declares_the_mapping_driver_contract() -> None:
    assert MappingDriverInterface in Driver.__mro__


def test_every_table_of_a_deployment_keeping_the_shipped_classes_is_loaded() -> None:
    with _loaded(Driver()) as metadata:
        assert set(metadata.tables) == {
            "two_factor_totp_credential",
            "two_factor_backup_code",
            "two_factor_trusted_device",
            "two_factor_email_credential",
            "two_factor_email_auth_code",
        }


def test_the_prefix_names_every_table() -> None:
    with _loaded(Driver("mfa_")) as metadata:
        assert set(metadata.tables) == {
            "mfa_totp_credential",
            "mfa_backup_code",
            "mfa_trusted_device",
            "mfa_email_credential",
            "mfa_email_auth_code",
        }


def test_every_shipped_model_is_mapped() -> None:
    with _loaded(Driver()):
        for model in (TotpCredential, BackupCode, TrustedDevice, EmailCredential, EmailAuthCode):
            assert class_mapper(model) is not None


def test_the_names_loaded_are_the_ones_reported() -> None:
    driver = Driver()
    metadata = MetaData()
    try:
        added = driver.load_metadata(metadata)

        assert set(added) == set(metadata.tables)
    finally:
        driver._dispose()


def test_loading_twice_adds_nothing_and_reports_nothing() -> None:
    driver = Driver()
    metadata = MetaData()
    try:
        _ = driver.load_metadata(metadata)
        before = set(metadata.tables)

        assert driver.load_metadata(metadata) == ()
        assert set(metadata.tables) == before
    finally:
        driver._dispose()


def test_a_model_already_mapped_onto_the_same_table_is_left_alone() -> None:
    driver = Driver()
    metadata = MetaData()
    try:
        _ = driver.load_metadata(metadata)
        mapped = class_mapper(TotpCredential)

        _ = driver.load_metadata(metadata)

        assert class_mapper(TotpCredential) is mapped
    finally:
        driver._dispose()


def test_no_shipped_table_is_built_for_a_model_the_application_maps() -> None:
    with _loaded(orm_driver(totp_credential_class=AppTotpCredential)) as metadata:
        assert "two_factor_totp_credential" not in metadata.tables
        assert "two_factor_backup_code" in metadata.tables


def test_a_shipped_class_the_application_replaced_is_left_unmapped() -> None:
    with (
        _loaded(orm_driver(trusted_device_class=AppTrustedDevice)),
        pytest.raises(UnmappedClassError),
    ):
        _ = class_mapper(TrustedDevice)


def test_a_model_kept_nowhere_gets_no_table() -> None:
    with _loaded(orm_driver(backup_code_class=None)) as metadata:
        assert "two_factor_backup_code" not in metadata.tables
        assert "two_factor_totp_credential" in metadata.tables


def test_a_deployment_sending_no_code_by_email_gets_no_email_table() -> None:
    with _loaded(orm_driver(email_credential_class=None, email_auth_code_class=None)) as metadata:
        assert "two_factor_email_credential" not in metadata.tables
        assert "two_factor_email_auth_code" not in metadata.tables
        assert "two_factor_backup_code" in metadata.tables


def test_a_deployment_mapping_every_class_itself_loads_nothing() -> None:
    driver = orm_driver(
        totp_credential_class=AppTotpCredential,
        backup_code_class=AppBackupCode,
        trusted_device_class=AppTrustedDevice,
        email_credential_class=AppEmailCredential,
        email_auth_code_class=AppEmailAuthCode,
    )
    try:
        assert driver.load_metadata(AppBase.metadata) == ()
    finally:
        driver._dispose()


def test_a_model_already_mapped_onto_another_table_is_refused_naming_both() -> None:
    first = Driver()
    second = Driver("mfa_")
    try:
        _ = first.load_metadata(MetaData())

        with pytest.raises(InvalidArgumentError) as refused:
            _ = second.load_metadata(MetaData())

        assert "TotpCredential" in str(refused.value)
        assert "two_factor_totp_credential" in str(refused.value)
        assert "mfa_totp_credential" in str(refused.value)
    finally:
        second._dispose()
        first._dispose()


def test_disposing_unmaps_what_the_driver_mapped() -> None:
    driver = Driver()
    _ = driver.load_metadata(MetaData())

    driver._dispose()

    with pytest.raises(UnmappedClassError):
        _ = class_mapper(TotpCredential)


def test_disposing_leaves_the_applications_classes_alone() -> None:
    driver = orm_driver(totp_credential_class=AppTotpCredential)
    _ = driver.load_metadata(MetaData())

    driver._dispose()

    assert class_mapper(AppTotpCredential) is not None


def test_a_disposed_driver_can_be_loaded_again() -> None:
    driver = Driver()
    _ = driver.load_metadata(MetaData())
    driver._dispose()
    try:
        _ = driver.load_metadata(MetaData())

        assert class_mapper(BackupCode) is not None
    finally:
        driver._dispose()
