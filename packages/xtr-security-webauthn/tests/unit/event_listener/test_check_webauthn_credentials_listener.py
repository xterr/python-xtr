"""The listener checking every step of a passkey sign-in's assertion on the passport check."""

from __future__ import annotations

import datetime
from typing import TYPE_CHECKING, cast, final

import pytest
from xtr_clock import MockClock
from xtr_security_core.exception import AuthenticationError, BadCredentialsError
from xtr_security_http.authenticator.passport.badge.authentication_method_badge import (
    AuthenticationMethodBadge,
)
from xtr_security_http.authenticator.passport.badge.user_badge import UserBadge
from xtr_security_http.authenticator.passport.credentials.password_credentials import (
    PasswordCredentials,
)
from xtr_security_http.authenticator.passport.passport import Passport
from xtr_security_http.event.check_passport_event import CheckPassportEvent
from xtr_security_http.util import base64url

from tests.support.announcements import Announcements
from tests.support.ceremonies import CHALLENGE, USER_HANDLE, record_of, request_options
from tests.support.locators import OneServiceLocator
from tests.support.records import a_user_entity
from tests.support.virtual_authenticator import Flags, VirtualAuthenticator
from xtr_security_webauthn.authentication.token.webauthn_token_attributes import (
    WebauthnTokenAttributes,
)
from xtr_security_webauthn.authenticator.passport.credentials.webauthn_credentials import (
    WebauthnCredentials,
)
from xtr_security_webauthn.authenticator_assertion_response_validator import (
    AuthenticatorAssertionResponseValidator,
)
from xtr_security_webauthn.ceremony_step.ceremony_step_manager_factory import (
    CeremonyStepManagerFactory,
)
from xtr_security_webauthn.event_listener.check_webauthn_credentials_listener import (
    CheckWebauthnCredentialsListener,
)
from xtr_security_webauthn.options_storage.options_item import OptionsItem
from xtr_security_webauthn.public_key_credential import PublicKeyCredential
from xtr_security_webauthn.repository import in_memory

if TYPE_CHECKING:
    from xtr_security_http.authenticator.authenticator_interface import AuthenticatorInterface

pytestmark = pytest.mark.anyio

_NOW = datetime.datetime(2026, 3, 1, 12, tzinfo=datetime.UTC)


@final
class _Bench:
    def __init__(self, *, flags: Flags | None = None, origin: str | None = None) -> None:
        self.authenticator = VirtualAuthenticator()
        _, self.credential = self.authenticator.create(CHALLENGE, USER_HANDLE)
        self.records = in_memory.CredentialRecordRepository()
        self.flags = flags
        self.origin = origin

    async def passport(self) -> Passport:
        record = await self.records.find_one_by_credential_id(self.credential.credential_id)
        if record is None:
            record = record_of(self.credential)
            await self.records.save_credential_record(record)
        document = self.authenticator.get(
            self.credential, CHALLENGE, flags=self.flags, origin=self.origin
        )
        item = OptionsItem.issue(request_options(), "firewall:main:login", issued_at=_NOW)
        credentials = WebauthnCredentials(
            PublicKeyCredential.from_json(document),
            item,
            record,
            a_user_entity(user_handle=USER_HANDLE),
        )
        return Passport(UserBadge("ada"), credentials)

    def listener(self) -> CheckWebauthnCredentialsListener:
        validator = AuthenticatorAssertionResponseValidator(
            CeremonyStepManagerFactory(), Announcements().dispatcher
        )
        return CheckWebauthnCredentialsListener(
            OneServiceLocator(validator).as_locator(),
            OneServiceLocator(self.records).as_locator(),
            clock=MockClock(_NOW),
        )


def _event(passport: Passport) -> CheckPassportEvent:
    return CheckPassportEvent(cast("AuthenticatorInterface", object()), passport)


async def test_it_checks_the_passport_just_below_the_password_check() -> None:
    assert CheckWebauthnCredentialsListener.get_subscribed_events() == {
        CheckPassportEvent: [("check_passport", 120)]
    }


async def test_an_assertion_passing_every_step_resolves_the_credentials_with_its_proof() -> None:
    bench = _Bench()
    passport = await bench.passport()

    await bench.listener().check_passport(_event(passport))

    credentials = passport.get_badge(WebauthnCredentials)
    assert credentials is not None
    assert credentials.is_resolved()
    badge = passport.get_badge(AuthenticationMethodBadge)
    assert badge is not None
    assert badge.get_methods() == ("pop", "user", "mfa")
    assert passport.get_attributes() == {
        WebauthnTokenAttributes.CREDENTIAL_ID: base64url(bench.credential.credential_id),
        WebauthnTokenAttributes.USER_HANDLE: base64url(USER_HANDLE),
        WebauthnTokenAttributes.USER_PRESENT: True,
        WebauthnTokenAttributes.USER_VERIFIED: True,
        WebauthnTokenAttributes.BACKUP_ELIGIBLE: False,
        WebauthnTokenAttributes.BACKUP_STATE: False,
    }


async def test_the_sign_in_is_counted_on_the_record_once() -> None:
    bench = _Bench()

    await bench.listener().check_passport(_event(await bench.passport()))

    stored = await bench.records.find_one_by_credential_id(bench.credential.credential_id)
    assert stored is not None
    assert stored.get_usage_count() == 1
    assert stored.get_last_used_at() == _NOW


async def test_a_presence_only_sign_in_proves_one_factor() -> None:
    bench = _Bench(flags=Flags(user_verified=False))
    passport = await bench.passport()

    await bench.listener().check_passport(_event(passport))

    badge = passport.get_badge(AuthenticationMethodBadge)
    assert badge is not None
    assert badge.get_methods() == ("pop", "user")
    assert passport.get_attributes()[WebauthnTokenAttributes.USER_VERIFIED] is False


async def test_the_same_assertion_counted_again_is_refused() -> None:
    bench = _Bench()
    await bench.listener().check_passport(_event(await bench.passport()))
    replayed = await bench.passport()
    stale = replayed.get_badge(WebauthnCredentials)
    assert stale is not None

    with pytest.raises(BadCredentialsError):
        await bench.listener().check_passport(_event(replayed))

    assert not stale.is_resolved()


async def test_a_step_refusing_leaves_the_credentials_unresolved_and_the_record_uncounted() -> None:
    bench = _Bench(origin="https://evil.test")
    passport = await bench.passport()

    with pytest.raises(AuthenticationError):
        await bench.listener().check_passport(_event(passport))

    credentials = passport.get_badge(WebauthnCredentials)
    assert credentials is not None
    assert not credentials.is_resolved()
    stored = await bench.records.find_one_by_credential_id(bench.credential.credential_id)
    assert stored is not None
    assert stored.get_usage_count() == 0


async def test_a_passport_of_another_kind_is_left_alone() -> None:
    passport = Passport(UserBadge("ada"), PasswordCredentials("secret"))

    await _Bench().listener().check_passport(_event(passport))

    assert passport.get_attributes() == {}
