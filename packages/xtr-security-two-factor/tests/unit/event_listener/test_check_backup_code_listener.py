"""Accepting a backup code wherever a second step asks for a provider's code."""

from __future__ import annotations

from typing import TYPE_CHECKING, Final

import pytest
from xtr_event_dispatcher import EventDispatcher
from xtr_password_hasher import PlaintextPasswordHasher
from xtr_security_http.authenticator.passport.badge.authentication_method_badge import (
    AuthenticationMethodBadge,
)
from xtr_security_http.event.check_passport_event import CheckPassportEvent

from tests.support.announcements import Announcements
from tests.support.logins import FirstFactorAuthenticator
from tests.support.providers import CODE, FakeProvider
from tests.support.sign_in import a_first_factor_token, a_passport, a_user
from xtr_security_two_factor.authentication.token.two_factor_token import TwoFactorToken
from xtr_security_two_factor.authenticator.passport.credentials.two_factor_code_credentials import (
    TwoFactorCodeCredentials,
)
from xtr_security_two_factor.backup_code.backup_code_manager import BackupCodeManager
from xtr_security_two_factor.event import BackupCodeConsumedEvent
from xtr_security_two_factor.event_listener.check_backup_code_listener import (
    CheckBackupCodeListener,
)
from xtr_security_two_factor.event_listener.check_two_factor_code_listener import (
    PRIORITY as PROVIDER_CHECK_PRIORITY,
)
from xtr_security_two_factor.event_listener.check_two_factor_code_listener import (
    CheckTwoFactorCodeListener,
)
from xtr_security_two_factor.exception import InvalidTwoFactorCodeError
from xtr_security_two_factor.provider.two_factor_provider_registry import (
    TwoFactorProviderRegistry,
)
from xtr_security_two_factor.repository.in_memory.backup_code_repository import (
    BackupCodeRepository,
)

if TYPE_CHECKING:
    from xtr_security_http.authenticator.passport.passport import Passport

pytestmark = pytest.mark.anyio

#: The user every sign-in of these tests is for.
_ADA: Final = a_user()


def _manager() -> BackupCodeManager:
    return BackupCodeManager(BackupCodeRepository(), PlaintextPasswordHasher(), count=3)


def _submitted(code: str, firewall_name: str = "main") -> tuple[Passport, CheckPassportEvent]:
    """Return a passport carrying ``code`` for ada's pending sign-in, and its check."""
    pending = TwoFactorToken(a_first_factor_token(_ADA), firewall_name, ["totp"], 1_700_000_000)
    pending.set_two_factor_provider_prepared("totp")
    passport = a_passport(_ADA, methods=())
    _ = passport.add_badge(TwoFactorCodeCredentials(pending, code))
    return passport, CheckPassportEvent(FirstFactorAuthenticator(), passport)


def _credentials_of(passport: Passport) -> TwoFactorCodeCredentials:
    credentials = passport.get_badge(TwoFactorCodeCredentials)
    assert credentials is not None
    return credentials


def _listener(
    manager: BackupCodeManager,
    announcements: Announcements | None = None,
    realm: str = "default",
) -> CheckBackupCodeListener:
    heard = announcements if announcements is not None else Announcements(BackupCodeConsumedEvent)
    return CheckBackupCodeListener(manager, heard.dispatcher, realm=realm)


def test_it_checks_a_code_before_the_providers_check() -> None:
    assert CheckBackupCodeListener.get_subscribed_events() == {
        CheckPassportEvent: ("check_passport", 64),
    }
    assert PROVIDER_CHECK_PRIORITY < 64


async def test_a_backup_code_is_resolved_and_spent() -> None:
    manager = _manager()
    codes = await manager.generate(_ADA)
    passport, event = _submitted(codes[0])

    await _listener(manager).check_passport(event)

    assert _credentials_of(passport).is_resolved()
    assert await manager.remaining(_ADA) == 2


async def test_a_backup_code_proves_the_step_in_place_of_the_provider() -> None:
    manager = _manager()
    codes = await manager.generate(_ADA)
    passport, event = _submitted(codes[0])

    await _listener(manager).check_passport(event)

    assert _credentials_of(passport).is_resolved_in_place_of_the_provider()


async def test_a_backup_code_states_a_one_time_password() -> None:
    manager = _manager()
    codes = await manager.generate(_ADA)
    passport, event = _submitted(codes[0])

    await _listener(manager).check_passport(event)

    badge = passport.get_badge(AuthenticationMethodBadge)
    assert badge is not None
    assert badge.get_methods() == ("otp",)


async def test_a_spent_code_is_announced_with_the_codes_left() -> None:
    manager = _manager()
    codes = await manager.generate(_ADA)
    announcements = Announcements(BackupCodeConsumedEvent)
    _, event = _submitted(codes[1], "admin")

    await _listener(manager, announcements).check_passport(event)

    assert announcements.events == [BackupCodeConsumedEvent(_ADA, 2, "admin")]


async def test_a_code_spent_already_is_left_for_the_providers_check() -> None:
    manager = _manager()
    codes = await manager.generate(_ADA)
    _ = await manager.invalidate_backup_code(_ADA, codes[0])
    announcements = Announcements(BackupCodeConsumedEvent)
    passport, event = _submitted(codes[0])

    await _listener(manager, announcements).check_passport(event)

    assert not _credentials_of(passport).is_resolved()
    assert passport.get_badge(AuthenticationMethodBadge) is None
    assert announcements.events == []


async def test_a_providers_code_is_left_for_the_providers_check() -> None:
    manager = _manager()
    _ = await manager.generate(_ADA)
    passport, event = _submitted(CODE)

    await _listener(manager).check_passport(event)

    assert not _credentials_of(passport).is_resolved()
    assert await manager.remaining(_ADA) == 3


async def test_a_code_another_check_proved_is_left_alone() -> None:
    manager = _manager()
    codes = await manager.generate(_ADA)
    passport, event = _submitted(codes[0])
    _credentials_of(passport).mark_resolved()

    await _listener(manager).check_passport(event)

    assert await manager.remaining(_ADA) == 3


async def test_a_passport_carrying_no_code_is_left_alone() -> None:
    manager = _manager()
    _ = await manager.generate(_ADA)

    await _listener(manager).check_passport(
        CheckPassportEvent(FirstFactorAuthenticator(), a_passport(_ADA)),
    )

    assert await manager.remaining(_ADA) == 3


async def test_the_codes_are_read_in_the_firewalls_realm() -> None:
    manager = _manager()
    codes = await manager.generate(_ADA, realm="staff")
    elsewhere, refused = _submitted(codes[0])
    there, accepted = _submitted(codes[0])

    await _listener(manager).check_passport(refused)
    await _listener(manager, realm="staff").check_passport(accepted)

    assert not _credentials_of(elsewhere).is_resolved()
    assert _credentials_of(there).is_resolved()


def _dispatcher_checking_both(
    manager: BackupCodeManager, provider: FakeProvider
) -> EventDispatcher:
    """Return a dispatcher running the backup-code check and the provider's, as a firewall does."""
    dispatcher = EventDispatcher()
    dispatcher.add_subscriber(
        CheckTwoFactorCodeListener(
            TwoFactorProviderRegistry({"totp": provider}), EventDispatcher()
        ),
    )
    dispatcher.add_subscriber(CheckBackupCodeListener(manager, EventDispatcher()))
    return dispatcher


async def test_beside_the_providers_check_a_backup_code_is_never_handed_to_the_provider() -> None:
    manager, provider = _manager(), FakeProvider()
    codes = await manager.generate(_ADA)
    passport, event = _submitted(codes[0])

    _ = await _dispatcher_checking_both(manager, provider).dispatch(event)

    assert _credentials_of(passport).is_resolved()
    assert provider.checked == []


async def test_beside_the_providers_check_a_providers_code_is_checked_by_it() -> None:
    manager, provider = _manager(), FakeProvider()
    _ = await manager.generate(_ADA)
    passport, event = _submitted(CODE)

    _ = await _dispatcher_checking_both(manager, provider).dispatch(event)

    assert _credentials_of(passport).is_resolved()
    assert provider.checked == [("ada", CODE)]


async def test_beside_the_providers_check_a_spent_backup_code_fails_the_sign_in() -> None:
    manager, provider = _manager(), FakeProvider()
    codes = await manager.generate(_ADA)
    _ = await manager.invalidate_backup_code(_ADA, codes[0])
    _, event = _submitted(codes[0])

    with pytest.raises(InvalidTwoFactorCodeError):
        _ = await _dispatcher_checking_both(manager, provider).dispatch(event)
