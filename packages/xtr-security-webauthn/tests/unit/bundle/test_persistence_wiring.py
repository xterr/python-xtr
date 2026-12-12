"""Registering where a deployment keeps its passkeys and their users, and what it refuses."""

from __future__ import annotations

from typing import final, override

import pytest
from xtr_event_dispatcher import EventDispatcher
from xtr_event_dispatcher_contracts import EventDispatcherInterface
from xtr_orm.bundle import OrmMappingsPass

from tests.support.wiring import RecordingBuilder, RecordingConfigurator
from xtr_security_webauthn.bundle import (
    CustomPersistenceConfig,
    InMemoryPersistenceConfig,
    OrmPersistenceConfig,
    WebauthnConfig,
)
from xtr_security_webauthn.bundle._no_persistence import UNCONFIGURED_STORES
from xtr_security_webauthn.bundle._persistence_wiring import (
    PERSISTENCE_ORM_CONNECTION,
    PERSISTENCE_ORM_ENABLED,
    PersistenceWiring,
)
from xtr_security_webauthn.exception import InvalidConfigurationError
from xtr_security_webauthn.persistence.mapping.driver import Driver
from xtr_security_webauthn.repository import in_memory, orm
from xtr_security_webauthn.repository.credential_record_repository_interface import (
    CredentialRecordRepositoryInterface,
)
from xtr_security_webauthn.repository.public_key_credential_user_entity_repository_interface import (  # noqa: E501 -- a module path cannot wrap
    PublicKeyCredentialUserEntityRepositoryInterface,
)
from xtr_security_webauthn.service.credentials_revoker import CredentialsRevoker
from xtr_security_webauthn.service.credentials_revoker_interface import (
    CredentialsRevokerInterface,
)

#: A store of the application's own: any class the configuration names.
_RECORDS = in_memory.CredentialRecordRepository


@final
class _Revoker(CredentialsRevokerInterface):
    """The revoker of the application's own."""

    @override
    async def revoke_credentials_for_user(self, realm: str, user_identifier: str) -> None:
        del realm, user_identifier


def _registered(
    config: WebauthnConfig, *bundles: str
) -> tuple[RecordingConfigurator, PersistenceWiring, RecordingBuilder]:
    configurator = RecordingConfigurator()
    builder = RecordingBuilder(*bundles, webauthn=config)
    wiring = PersistenceWiring()
    _ = wiring.mappings_pass(builder.as_builder())
    wiring.register(config, configurator.as_configurator(), builder.as_builder())
    return configurator, wiring, builder


def test_passkeys_kept_in_this_process_are_kept_in_the_in_memory_stores() -> None:
    configurator, _, _ = _registered(WebauthnConfig(persistence=InMemoryPersistenceConfig()))

    assert configurator.aliases == {
        (CredentialRecordRepositoryInterface, None): (in_memory.CredentialRecordRepository, None),
        (PublicKeyCredentialUserEntityRepositoryInterface, None): (
            in_memory.PublicKeyCredentialUserEntityRepository,
            None,
        ),
        (CredentialsRevokerInterface, None): (CredentialsRevoker, None),
    }


def test_the_revoker_built_revokes_through_the_two_stores_and_announces_on_the_dispatcher() -> None:
    configurator, _, _ = _registered(WebauthnConfig(persistence=InMemoryPersistenceConfig()))
    definition = configurator.registered(CredentialsRevoker)
    dispatcher = EventDispatcher()

    built = definition.provider(
        in_memory.CredentialRecordRepository(),
        in_memory.PublicKeyCredentialUserEntityRepository(),
        dispatcher,
    )

    assert definition.parameters["event_dispatcher"] is EventDispatcherInterface
    assert isinstance(built, CredentialsRevoker)
    assert built._event_dispatcher is dispatcher


def test_with_no_persistence_every_store_refuses_naming_the_setting_when_asked_for() -> None:
    configurator, _, _ = _registered(WebauthnConfig())

    assert configurator.types() == list(UNCONFIGURED_STORES)
    for definition in configurator.definitions:
        with pytest.raises(InvalidConfigurationError, match='"persistence" is not configured'):
            _ = definition.provider()


def test_a_store_the_application_named_is_used_and_one_left_unnamed_refuses_naming_it() -> None:
    config = WebauthnConfig(
        persistence=CustomPersistenceConfig(credential_record_repository=_RECORDS)
    )

    configurator, _, _ = _registered(config)

    unnamed = configurator.registered(PublicKeyCredentialUserEntityRepositoryInterface)
    assert configurator.aliases[(CredentialRecordRepositoryInterface, None)] == (_RECORDS, None)
    assert configurator.aliases[(CredentialsRevokerInterface, None)] == (CredentialsRevoker, None)
    with pytest.raises(InvalidConfigurationError, match=r"persistence\.user_entity_repository"):
        _ = unnamed.provider()


def test_a_revoker_the_application_named_is_used() -> None:
    config = WebauthnConfig(persistence=CustomPersistenceConfig(credentials_revoker=_Revoker))

    configurator, _, _ = _registered(config)

    assert configurator.aliases[(CredentialsRevokerInterface, None)] == (_Revoker, None)
    assert CredentialsRevoker not in configurator.types()


def test_a_store_named_and_never_registered_is_refused_naming_its_setting() -> None:
    config = WebauthnConfig(
        persistence=CustomPersistenceConfig(credential_record_repository=_RECORDS)
    )
    _, wiring, _ = _registered(config)

    with pytest.raises(
        InvalidConfigurationError, match=r"persistence\.credential_record_repository"
    ):
        wiring.refuse_what_nothing_can_serve(RecordingBuilder().as_builder())
    wiring.refuse_what_nothing_can_serve(RecordingBuilder(registered=(_RECORDS,)).as_builder())


def test_a_database_with_no_orm_bundle_registers_nothing_and_is_refused_naming_it() -> None:
    configurator, wiring, builder = _registered(WebauthnConfig(persistence=OrmPersistenceConfig()))

    assert (configurator.definitions, configurator.aliases) == ([], {})
    assert wiring.mappings_pass(builder.as_builder()) is None
    with pytest.raises(InvalidConfigurationError, match="orm bundle"):
        wiring.refuse_what_nothing_can_serve(builder.as_builder())


def test_a_database_is_kept_through_the_connection_named_with_the_orm_bundle_active() -> None:
    persistence = OrmPersistenceConfig(connection="passkeys", table_prefix="p_")
    config = WebauthnConfig(persistence=persistence)
    configurator = RecordingConfigurator()
    builder = RecordingBuilder("orm", webauthn=config)
    wiring = PersistenceWiring()

    mappings = wiring.mappings_pass(builder.as_builder())
    wiring.register(config, configurator.as_configurator(), builder.as_builder())
    wiring.refuse_what_nothing_can_serve(builder.as_builder())

    assert isinstance(mappings, OrmMappingsPass)
    assert isinstance(mappings._driver, Driver)
    assert mappings._driver._table_prefix == "p_"
    assert builder.parameters[PERSISTENCE_ORM_ENABLED] is True
    assert builder.parameters[PERSISTENCE_ORM_CONNECTION] == "passkeys"
    assert configurator.aliases[(CredentialRecordRepositoryInterface, None)] == (
        orm.CredentialRecordRepository,
        None,
    )
    assert configurator.aliases[(PublicKeyCredentialUserEntityRepositoryInterface, None)] == (
        orm.PublicKeyCredentialUserEntityRepository,
        None,
    )
