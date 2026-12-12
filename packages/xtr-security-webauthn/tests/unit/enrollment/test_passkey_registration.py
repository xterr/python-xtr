"""A passkey registered for a signed-in user: its options, then its response."""

from __future__ import annotations

import asyncio
import datetime
from dataclasses import replace
from typing import TYPE_CHECKING, final

import pytest
from xtr_clock import MockClock
from xtr_http_foundation import MemorySessionStorage, Session
from xtr_security_core.user.in_memory_user import InMemoryUser
from xtr_security_http.event.factor_changed_event import FactorChangedEvent

from tests.support.announcements import Announcements
from tests.support.records import a_credential_record, a_user_entity
from tests.support.sessions import in_a_session
from tests.support.virtual_authenticator import VirtualAuthenticator
from xtr_security_webauthn.authenticator_attestation_response_validator import (
    AuthenticatorAttestationResponseValidator,
)
from xtr_security_webauthn.ceremony_step.ceremony_step_manager_factory import (
    CeremonyStepManagerFactory,
)
from xtr_security_webauthn.current_user_entity_guesser import CurrentUserEntityGuesser
from xtr_security_webauthn.enrollment.passkey_registration import PasskeyRegistration
from xtr_security_webauthn.exception import (
    AuthenticatorResponseVerificationError,
    CredentialAlreadyRegisteredError,
    RegistrationConflictError,
)
from xtr_security_webauthn.model.abstract_user_entity import AbstractUserEntity
from xtr_security_webauthn.options.public_key_credential_creation_options_factory import (
    PublicKeyCredentialCreationOptionsFactory,
)
from xtr_security_webauthn.options_storage.options_item import OptionsItem
from xtr_security_webauthn.options_storage.session_options_storage import SessionOptionsStorage
from xtr_security_webauthn.public_key_credential import PublicKeyCredential
from xtr_security_webauthn.public_key_credential_rp_entity import PublicKeyCredentialRpEntity
from xtr_security_webauthn.repository import in_memory
from xtr_security_webauthn.user_entity_generator import UserEntityGenerator

if TYPE_CHECKING:
    from xtr_http_message_contracts import ServerRequestInterface

    from xtr_security_webauthn.public_key_credential_creation_options import (
        PublicKeyCredentialCreationOptions,
    )

pytestmark = pytest.mark.anyio

_NOW = datetime.datetime(2026, 3, 1, 12, tzinfo=datetime.UTC)


class _AppUserEntity(AbstractUserEntity):
    """An application's own entity class, configured in place of the shipped one."""


@final
class _Bench:
    """The stores, a session, and the registration over them."""

    def __init__(self) -> None:
        self.entities = in_memory.PublicKeyCredentialUserEntityRepository()
        self.records = in_memory.CredentialRecordRepository()
        self.request: ServerRequestInterface = in_a_session(Session(MemorySessionStorage()))
        self.storage = SessionOptionsStorage(MockClock(_NOW))
        self.authenticator = VirtualAuthenticator()
        dispatcher = Announcements().dispatcher
        self.announcements = Announcements(FactorChangedEvent)
        self.registration = PasskeyRegistration(
            PublicKeyCredentialCreationOptionsFactory(
                PublicKeyCredentialRpEntity(id="testserver", name="Test"), dispatcher
            ),
            self.storage,
            CurrentUserEntityGuesser(self.entities, UserEntityGenerator(clock=MockClock(_NOW))),
            self.entities,
            self.records,
            AuthenticatorAttestationResponseValidator(
                CeremonyStepManagerFactory(), dispatcher, clock=MockClock(_NOW)
            ),
            self.announcements.dispatcher,
            user_entity_class=_AppUserEntity,
            clock=MockClock(_NOW),
        )

    async def begin(self, user: str = "ada") -> PublicKeyCredentialCreationOptions:
        return await self.registration.begin(
            self.request,
            InMemoryUser(user),
            realm="default",
            creation_profile="default",
            firewall_name="main",
        )

    def answered(self, options: PublicKeyCredentialCreationOptions) -> PublicKeyCredential:
        document, _ = self.authenticator.create(options.challenge, options.user.id)
        return PublicKeyCredential.from_json(document)

    async def finish(
        self, credential: PublicKeyCredential, *, user: str = "ada", label: str = ""
    ) -> object:
        return await self.registration.finish(
            self.request,
            InMemoryUser(user),
            credential,
            realm="default",
            firewall_name="main",
            label=label,
        )


async def test_the_options_name_the_user_under_a_new_handle_and_wait_for_the_response() -> None:
    bench = _Bench()

    options = await bench.begin()

    assert options.user.name == "ada"
    assert len(options.user.id) == 32
    assert options.exclude_credentials == ()
    assert await bench.entities.find_one_by_user_identifier("default", "ada") is None
    item = await bench.storage.take(bench.request, options.challenge)
    assert item is not None
    assert item.scope == "firewall:main:registration"
    assert item.user_entity is not None
    assert item.user_entity.get_user_handle() == options.user.id


async def test_the_passkeys_a_user_holds_are_excluded_under_their_handle() -> None:
    bench = _Bench()
    entity = a_user_entity()
    assert await bench.entities.save_user_entity(entity)
    await bench.records.save_credential_record(a_credential_record())

    options = await bench.begin()

    assert options.user.id == entity.get_user_handle()
    assert [descriptor.id for descriptor in options.exclude_credentials] == [
        a_credential_record().get_credential_id()
    ]


async def test_a_first_passkey_stores_the_user_as_the_configured_class_then_the_record() -> None:
    bench = _Bench()
    options = await bench.begin()
    credential = bench.answered(options)

    record = await bench.finish(credential, label="Laptop")

    entity = await bench.entities.find_one_by_user_identifier("default", "ada")
    assert isinstance(entity, _AppUserEntity)
    assert entity.get_user_handle() == options.user.id
    stored = await bench.records.find_one_by_credential_id(credential.raw_id)
    assert stored is record
    assert stored is not None
    assert stored.get_label() == "Laptop"
    assert stored.get_user_handle() == options.user.id


async def test_a_further_passkey_is_stored_under_the_entity_held() -> None:
    bench = _Bench()
    entity = a_user_entity()
    assert await bench.entities.save_user_entity(entity)
    credential = bench.answered(await bench.begin())

    _ = await bench.finish(credential)

    held = await bench.entities.find_one_by_user_identifier("default", "ada")
    assert held is entity
    stored = await bench.records.find_one_by_credential_id(credential.raw_id)
    assert stored is not None
    assert stored.get_label() == ""


async def test_a_passkey_stored_is_announced_as_enrolled_for_the_user_and_realm() -> None:
    bench = _Bench()
    credential = bench.answered(await bench.begin())

    _ = await bench.finish(credential)

    (event,) = bench.announcements.events
    assert isinstance(event, FactorChangedEvent)
    assert (
        event.get_user().get_user_identifier(),
        event.get_realm(),
        event.get_kind(),
        event.get_change(),
    ) == ("ada", "default", "passkey", "enrolled")


async def test_options_another_user_asked_for_are_refused_and_nothing_stored() -> None:
    bench = _Bench()
    credential = bench.answered(await bench.begin("grace"))

    with pytest.raises(AuthenticatorResponseVerificationError):
        _ = await bench.finish(credential, user="ada")

    assert await bench.records.find_one_by_credential_id(credential.raw_id) is None
    assert await bench.entities.find_one_by_user_identifier("default", "grace") is None
    assert bench.announcements.events == []


async def test_a_response_no_options_wait_for_is_refused() -> None:
    bench = _Bench()
    options = await bench.begin()
    credential = bench.answered(options)
    _ = await bench.storage.take(bench.request, options.challenge)

    with pytest.raises(AuthenticatorResponseVerificationError):
        _ = await bench.finish(credential)


async def test_options_of_another_ceremony_are_refused() -> None:
    bench = _Bench()
    options = await bench.begin()
    item = await bench.storage.take(bench.request, options.challenge)
    assert item is not None
    await bench.storage.store(bench.request, replace(item, scope="firewall:other:registration"))

    with pytest.raises(AuthenticatorResponseVerificationError):
        _ = await bench.finish(bench.answered(options))


async def test_an_assertion_is_no_registration() -> None:
    bench = _Bench()
    options = await bench.begin()
    _, made = bench.authenticator.create(options.challenge, options.user.id)
    assertion = PublicKeyCredential.from_json(bench.authenticator.get(made, options.challenge))

    with pytest.raises(AuthenticatorResponseVerificationError):
        _ = await bench.finish(assertion)


async def test_a_credential_id_registered_already_is_refused_and_the_record_kept() -> None:
    bench = _Bench()
    credential = bench.answered(await bench.begin())
    held = a_credential_record(credential.raw_id, user_handle=b"\x09" * 32)
    await bench.records.save_credential_record(held)

    with pytest.raises(CredentialAlreadyRegisteredError):
        _ = await bench.finish(credential)

    assert await bench.records.find_one_by_credential_id(credential.raw_id) is held
    assert bench.announcements.events == []


async def test_a_first_registration_lost_to_another_is_a_conflict() -> None:
    bench = _Bench()
    first, second = await asyncio.gather(bench.begin(), bench.begin())
    assert first.user.id != second.user.id
    _ = await bench.finish(bench.answered(first))

    with pytest.raises(RegistrationConflictError):
        _ = await bench.finish(bench.answered(second))

    assert len(bench.announcements.events) == 1


async def test_the_item_issued_lives_as_long_as_the_options_say() -> None:
    bench = _Bench()

    options = await bench.begin()

    item = await bench.storage.take(bench.request, options.challenge)
    assert isinstance(item, OptionsItem)
    assert item.expires_at == _NOW + datetime.timedelta(milliseconds=options.timeout or 0)
