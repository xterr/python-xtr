"""Registering where a deployment keeps its users' second factors.

The application-level outcome of each persistence is the integration suite's
(``tests/integration/test_persistence.py``); this is what the wiring registers.
"""

from __future__ import annotations

import inspect
from typing import cast

import pytest
from xtr_orm.bundle import OrmMappingsPass

from tests.support.custom_repositories import (
    ApplicationCredentialsRevoker,
    ApplicationTotpCredentialStore,
)
from tests.support.wiring import RecordingConfigurator, with_peers
from xtr_security_two_factor.bundle._no_persistence import UNCONFIGURED_STORES
from xtr_security_two_factor.bundle._persistence_wiring import (
    PERSISTENCE_ORM_CONNECTION,
    PERSISTENCE_ORM_ENABLED,
    PersistenceWiring,
    credentials_revoker_factory,
)
from xtr_security_two_factor.bundle.backup_codes_config import BackupCodesConfig
from xtr_security_two_factor.bundle.email_config import EmailConfig
from xtr_security_two_factor.bundle.persistence_configs import (
    CustomPersistenceConfig,
    InMemoryPersistenceConfig,
    OrmPersistenceConfig,
)
from xtr_security_two_factor.bundle.totp_config import TotpConfig
from xtr_security_two_factor.bundle.trusted_device_config import TrustedDeviceConfig
from xtr_security_two_factor.bundle.two_factor_config import TwoFactorConfig
from xtr_security_two_factor.exception import InvalidConfigurationError
from xtr_security_two_factor.repository.backup_code_repository_interface import (
    BackupCodeRepositoryInterface,
)
from xtr_security_two_factor.repository.email_auth_code_repository_interface import (
    EmailAuthCodeRepositoryInterface,
)
from xtr_security_two_factor.repository.email_credential_repository_interface import (
    EmailCredentialRepositoryInterface,
)
from xtr_security_two_factor.repository.in_memory.trusted_device_repository import (
    TrustedDeviceRepository,
)
from xtr_security_two_factor.repository.orm import (
    BackupCodeRepository as StoredBackupCodeRepository,
)
from xtr_security_two_factor.repository.orm import (
    EmailAuthCodeRepository as StoredEmailAuthCodeRepository,
)
from xtr_security_two_factor.repository.orm import (
    EmailCredentialRepository as StoredEmailCredentialRepository,
)
from xtr_security_two_factor.repository.orm import (
    TotpCredentialRepository as StoredTotpCredentialRepository,
)
from xtr_security_two_factor.repository.orm import (
    TrustedDeviceRepository as StoredTrustedDeviceRepository,
)
from xtr_security_two_factor.repository.totp_credential_repository_interface import (
    TotpCredentialRepositoryInterface,
)
from xtr_security_two_factor.repository.trusted_device_repository_interface import (
    TrustedDeviceRepositoryInterface,
)
from xtr_security_two_factor.service.credentials_revoker import CredentialsRevoker
from xtr_security_two_factor.service.credentials_revoker_interface import (
    CredentialsRevokerInterface,
)


def _registered(config: TwoFactorConfig) -> RecordingConfigurator:
    """Return what the wiring registers for ``config``."""
    services = RecordingConfigurator()
    PersistenceWiring().register(config, services.as_configurator(), with_peers())
    return services


#: An authenticator app, switched on.
_OFFERED = TotpConfig(enabled=True)

#: Backup codes, switched on.
_BACKUP_CODES = BackupCodesConfig(enabled=True)

#: Trusted browsers, switched on.
_TRUSTED_DEVICE = TrustedDeviceConfig(enabled=True)

#: Codes sent by email, switched on.
_EMAIL = EmailConfig(enabled=True)

_STORED = TwoFactorConfig(
    persistence=OrmPersistenceConfig(connection="reports"),
    totp=_OFFERED,
    backup_codes=_BACKUP_CODES,
    trusted_device=_TRUSTED_DEVICE,
    email=_EMAIL,
)


def test_with_no_persistence_every_store_stands_in() -> None:
    services = _registered(
        TwoFactorConfig(
            totp=_OFFERED,
            backup_codes=_BACKUP_CODES,
            trusted_device=_TRUSTED_DEVICE,
            email=_EMAIL,
        ),
    )

    assert [definition.service_type for definition in services.definitions] == list(
        UNCONFIGURED_STORES,
    )
    assert services.aliases == {}


def test_with_no_persistence_a_factor_switched_off_has_no_stand_in() -> None:
    services = _registered(TwoFactorConfig())

    assert TotpCredentialRepositoryInterface not in [
        definition.service_type for definition in services.definitions
    ]
    assert BackupCodeRepositoryInterface not in [
        definition.service_type for definition in services.definitions
    ]
    assert TrustedDeviceRepositoryInterface not in [
        definition.service_type for definition in services.definitions
    ]
    assert EmailCredentialRepositoryInterface not in [
        definition.service_type for definition in services.definitions
    ]
    assert EmailAuthCodeRepositoryInterface not in [
        definition.service_type for definition in services.definitions
    ]


def test_in_this_process_every_interface_reaches_a_store() -> None:
    services = _registered(
        TwoFactorConfig(
            persistence=InMemoryPersistenceConfig(),
            totp=_OFFERED,
            backup_codes=_BACKUP_CODES,
            trusted_device=_TRUSTED_DEVICE,
            email=_EMAIL,
        ),
    )

    assert set(services.aliases) == {
        (TotpCredentialRepositoryInterface, None),
        (BackupCodeRepositoryInterface, None),
        (TrustedDeviceRepositoryInterface, None),
        (EmailCredentialRepositoryInterface, None),
        (EmailAuthCodeRepositoryInterface, None),
        (CredentialsRevokerInterface, None),
    }


def test_in_this_process_a_factor_switched_off_has_no_repository_and_no_revoking() -> None:
    services = _registered(TwoFactorConfig(persistence=InMemoryPersistenceConfig()))

    factory = services.registered(CredentialsRevoker, None).provider

    assert (TotpCredentialRepositoryInterface, None) not in services.aliases
    assert (BackupCodeRepositoryInterface, None) not in services.aliases
    assert (TrustedDeviceRepositoryInterface, None) not in services.aliases
    assert (EmailCredentialRepositoryInterface, None) not in services.aliases
    assert (EmailAuthCodeRepositoryInterface, None) not in services.aliases
    assert "totp_credential_repository" not in factory.__annotations__
    assert "backup_code_repository" not in factory.__annotations__
    assert "trusted_device_repository" not in factory.__annotations__
    assert "email_credential_repository" not in factory.__annotations__
    assert "email_auth_code_repository" not in factory.__annotations__


def test_in_this_process_the_trusted_browsers_are_built_on_the_applications_clock() -> None:
    services = _registered(
        TwoFactorConfig(persistence=InMemoryPersistenceConfig(), trusted_device=_TRUSTED_DEVICE),
    )

    factory = services.registered(TrustedDeviceRepository, None).provider

    assert "clock" in factory.__annotations__


def test_in_the_applications_stores_a_named_revoker_is_the_one_reached() -> None:
    services = _registered(
        TwoFactorConfig(
            persistence=CustomPersistenceConfig(
                totp_credential_repository=ApplicationTotpCredentialStore,
                credentials_revoker=ApplicationCredentialsRevoker,
            ),
        ),
    )

    assert services.aliases[CredentialsRevokerInterface, None] == (
        ApplicationCredentialsRevoker,
        None,
    )
    assert all(
        definition.service_type is not CredentialsRevoker for definition in services.definitions
    )


def test_in_the_applications_stores_the_bundles_revoker_names_only_the_stores_named() -> None:
    services = _registered(
        TwoFactorConfig(
            persistence=CustomPersistenceConfig(
                totp_credential_repository=ApplicationTotpCredentialStore,
            ),
            totp=_OFFERED,
        ),
    )

    factory = services.registered(CredentialsRevoker, None).provider

    assert set(factory.__annotations__) == {"totp_credential_repository", "return"}


def test_in_the_applications_stores_an_app_switched_on_with_no_store_is_refused() -> None:
    wiring = PersistenceWiring()
    builder = with_peers()
    wiring.register(
        TwoFactorConfig(persistence=CustomPersistenceConfig(), totp=_OFFERED),
        RecordingConfigurator().as_configurator(),
        builder,
    )

    with pytest.raises(InvalidConfigurationError, match=r"totp_credential_repository \(needed by"):
        wiring.refuse_what_nothing_can_serve(builder)


def test_in_the_applications_stores_backup_codes_switched_on_with_no_store_are_refused() -> None:
    wiring = PersistenceWiring()
    builder = with_peers()
    wiring.register(
        TwoFactorConfig(persistence=CustomPersistenceConfig(), backup_codes=_BACKUP_CODES),
        RecordingConfigurator().as_configurator(),
        builder,
    )

    with pytest.raises(InvalidConfigurationError, match=r"backup_code_repository \(needed by"):
        wiring.refuse_what_nothing_can_serve(builder)


def test_in_the_applications_stores_trusted_browsers_switched_on_with_no_store_are_refused() -> (
    None
):
    wiring = PersistenceWiring()
    builder = with_peers()
    wiring.register(
        TwoFactorConfig(persistence=CustomPersistenceConfig(), trusted_device=_TRUSTED_DEVICE),
        RecordingConfigurator().as_configurator(),
        builder,
    )

    with pytest.raises(InvalidConfigurationError, match=r"trusted_device_repository \(needed by"):
        wiring.refuse_what_nothing_can_serve(builder)


def test_in_the_applications_stores_codes_by_email_switched_on_with_no_store_are_refused() -> None:
    wiring = PersistenceWiring()
    builder = with_peers()
    wiring.register(
        TwoFactorConfig(persistence=CustomPersistenceConfig(), email=_EMAIL),
        RecordingConfigurator().as_configurator(),
        builder,
    )

    with pytest.raises(InvalidConfigurationError, match=r"email_credential_repository \(needed by"):
        wiring.refuse_what_nothing_can_serve(builder)


def test_in_the_applications_stores_an_app_switched_off_needs_no_store() -> None:
    wiring = PersistenceWiring()
    builder = with_peers()
    wiring.register(
        TwoFactorConfig(persistence=CustomPersistenceConfig()),
        RecordingConfigurator().as_configurator(),
        builder,
    )

    wiring.refuse_what_nothing_can_serve(builder)


def test_the_revoker_factory_names_every_repository_kept() -> None:
    factory = credentials_revoker_factory(
        totp_credentials=True,
        backup_codes=True,
        trusted_devices=True,
        email=True,
    )

    assert factory.__annotations__ == {
        "return": CredentialsRevoker,
        "totp_credential_repository": TotpCredentialRepositoryInterface,
        "backup_code_repository": BackupCodeRepositoryInterface,
        "trusted_device_repository": TrustedDeviceRepositoryInterface,
        "email_credential_repository": EmailCredentialRepositoryInterface,
        "email_auth_code_repository": EmailAuthCodeRepositoryInterface,
    }


def test_the_revoker_factory_leaves_a_repository_not_kept_at_its_default() -> None:
    factory = credentials_revoker_factory(
        totp_credentials=False,
        backup_codes=True,
        trusted_devices=False,
        email=False,
    )

    parameters = inspect.signature(factory).parameters

    assert "totp_credential_repository" not in factory.__annotations__
    assert cast("object", parameters["totp_credential_repository"].default) is None
    assert "email_auth_code_repository" not in factory.__annotations__
    assert cast("object", parameters["email_auth_code_repository"].default) is None


def test_the_revoker_factory_builds_the_bundles_revoker() -> None:
    factory = credentials_revoker_factory(
        totp_credentials=False,
        backup_codes=False,
        trusted_devices=False,
        email=False,
    )

    assert isinstance(cast("object", factory()), CredentialsRevoker)


def test_with_the_orm_bundle_active_the_mappings_pass_is_built() -> None:
    assert isinstance(PersistenceWiring().mappings_pass(with_peers("orm")), OrmMappingsPass)


def test_without_the_orm_bundle_no_mappings_pass_is_built() -> None:
    assert PersistenceWiring().mappings_pass(with_peers()) is None


def test_in_a_database_every_interface_reaches_a_stored_repository() -> None:
    services = RecordingConfigurator()

    PersistenceWiring().register(_STORED, services.as_configurator(), with_peers("orm"))

    assert services.aliases == {
        (TotpCredentialRepositoryInterface, None): (StoredTotpCredentialRepository, None),
        (BackupCodeRepositoryInterface, None): (StoredBackupCodeRepository, None),
        (TrustedDeviceRepositoryInterface, None): (StoredTrustedDeviceRepository, None),
        (EmailCredentialRepositoryInterface, None): (StoredEmailCredentialRepository, None),
        (EmailAuthCodeRepositoryInterface, None): (StoredEmailAuthCodeRepository, None),
        (CredentialsRevokerInterface, None): (CredentialsRevoker, None),
    }


def test_in_a_database_an_app_switched_off_has_no_repository() -> None:
    services = RecordingConfigurator()
    config = TwoFactorConfig(persistence=OrmPersistenceConfig(connection="reports"))

    PersistenceWiring().register(config, services.as_configurator(), with_peers("orm"))

    assert (TotpCredentialRepositoryInterface, None) not in services.aliases
    assert (TrustedDeviceRepositoryInterface, None) not in services.aliases
    assert (EmailCredentialRepositoryInterface, None) not in services.aliases
    assert (EmailAuthCodeRepositoryInterface, None) not in services.aliases


def test_in_a_database_the_mappings_pass_is_told_the_connection() -> None:
    builder = with_peers("orm")

    PersistenceWiring().register(_STORED, RecordingConfigurator().as_configurator(), builder)

    assert builder.get_parameter(PERSISTENCE_ORM_ENABLED) is True
    assert builder.get_parameter(PERSISTENCE_ORM_CONNECTION) == "reports"


def test_in_a_database_without_the_orm_bundle_nothing_is_registered() -> None:
    services = RecordingConfigurator()

    PersistenceWiring().register(_STORED, services.as_configurator(), with_peers())

    assert services.definitions == []
    assert services.aliases == {}


def test_in_a_database_without_the_orm_bundle_the_build_is_refused() -> None:
    wiring = PersistenceWiring()
    builder = with_peers()
    wiring.register(_STORED, RecordingConfigurator().as_configurator(), builder)

    with pytest.raises(InvalidConfigurationError, match="orm bundle is not active"):
        wiring.refuse_what_nothing_can_serve(builder)


def test_in_a_database_with_the_orm_bundle_nothing_is_refused() -> None:
    wiring = PersistenceWiring()
    builder = with_peers("orm")
    wiring.register(_STORED, RecordingConfigurator().as_configurator(), builder)

    wiring.refuse_what_nothing_can_serve(builder)
