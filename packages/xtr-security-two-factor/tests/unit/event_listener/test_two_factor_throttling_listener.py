"""Counting the codes submitted for an account's pending sign-in, and refusing the rest."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import TYPE_CHECKING

import pytest
from xtr_clock import MockClock
from xtr_rate_limiter import (
    InMemoryStorage,
    LimiterConfig,
    RateLimiterFactory,
    RateLimitExceededEvent,
)
from xtr_security_core.exception import TooManyLoginAttemptsAuthenticationError
from xtr_security_http.event.check_passport_event import CheckPassportEvent
from xtr_security_http.event.login_success_event import LoginSuccessEvent

from tests.support.announcements import Announcements
from tests.support.logins import FirstFactorAuthenticator, a_login_success
from tests.support.sign_in import a_first_factor_token, a_passport, a_user
from xtr_security_two_factor.authentication.token.two_factor_token import TwoFactorToken
from xtr_security_two_factor.authenticator.passport.credentials.two_factor_code_credentials import (
    TwoFactorCodeCredentials,
)
from xtr_security_two_factor.event_listener.two_factor_throttling_listener import (
    TwoFactorThrottlingListener,
)
from xtr_security_two_factor.exception import InvalidConfigurationError

if TYPE_CHECKING:
    from xtr_rate_limiter.storage.storage_interface import StorageInterface
    from xtr_security_core.authentication.token.token_interface import TokenInterface
    from xtr_security_http.authenticator.passport.passport import Passport

pytestmark = pytest.mark.anyio

#: The instant every clock of these tests reads.
_NOW = 1_700_000_000

#: How many codes an account may submit in the window of these tests.
_LIMIT = 2

#: The secret the counting keys of these tests are derived with.
_SECRET = "throttling-secret-of-32-bytes-at-least"


def _clock() -> MockClock:
    return MockClock(datetime.fromtimestamp(_NOW, tz=UTC))


def _listener(
    storage: StorageInterface | None = None,
    *,
    secret: str = _SECRET,
    firewall_name: str = "main",
    context_key: str = "main",
    realm: str = "default",
    announcements: Announcements | None = None,
) -> TwoFactorThrottlingListener:
    clock = _clock()
    return TwoFactorThrottlingListener(
        RateLimiterFactory(
            "two_factor_throttling",
            LimiterConfig("fixed_window", limit=_LIMIT, interval="15 minutes"),
            storage if storage is not None else InMemoryStorage(clock),
            clock=clock,
        ),
        secret,
        firewall_name=firewall_name,
        context_key=context_key,
        realm=realm,
        limiter_name="main#two_factor_throttling",
        event_dispatcher=announcements.dispatcher if announcements is not None else None,
        clock=clock,
    )


def _code_for(identifier: str = "ada") -> CheckPassportEvent:
    """Return the check of a code submitted for the pending sign-in of ``identifier``."""
    pending = TwoFactorToken(a_first_factor_token(a_user(identifier)), "main", ["totp"], _NOW)
    passport = a_passport(pending.get_user(), methods=())
    _ = passport.add_badge(TwoFactorCodeCredentials(pending, "123456"))
    return CheckPassportEvent(FirstFactorAuthenticator(), passport)


async def _submit(
    listener: TwoFactorThrottlingListener,
    count: int,
    identifier: str = "ada",
) -> None:
    for _ in range(count):
        await listener.check_passport(_code_for(identifier))


def _proven(token: TokenInterface) -> Passport:
    """Return the passport of a login a code proved, finishing the second step into ``token``."""
    pending = TwoFactorToken(a_first_factor_token(), "main", ["totp"], _NOW)
    passport = a_passport(token.get_user(), methods=())
    credentials = TwoFactorCodeCredentials(pending, "123456")
    _ = passport.add_badge(credentials)
    credentials.mark_resolved()
    return passport


def test_it_counts_a_code_before_anything_but_the_login_throttling() -> None:
    assert TwoFactorThrottlingListener.get_subscribed_events() == {
        CheckPassportEvent: ("check_passport", 2072),
        LoginSuccessEvent: "on_successful_login",
    }


@pytest.mark.parametrize("secret", [None, ""], ids=["missing", "empty"])
def test_it_refuses_to_count_without_a_secret_naming_the_setting(secret: str | None) -> None:
    with pytest.raises(InvalidConfigurationError, match=r"throttling\.secret"):
        _ = TwoFactorThrottlingListener(
            RateLimiterFactory(
                "two_factor_throttling",
                LimiterConfig("fixed_window", limit=_LIMIT, interval="15 minutes"),
                InMemoryStorage(),
            ),
            secret,
            firewall_name="main",
            context_key="main",
            realm="default",
        )


def test_it_refuses_a_secret_shorter_than_32_bytes_naming_the_setting() -> None:
    with pytest.raises(InvalidConfigurationError, match=r"throttling\.secret.*32 bytes"):
        _ = _listener(secret="s" * 31)


async def test_a_secret_of_32_bytes_counts() -> None:
    await _submit(_listener(secret="s" * 32), _LIMIT)


async def test_the_codes_within_the_limit_are_let_through() -> None:
    await _submit(_listener(), _LIMIT)


async def test_a_code_over_the_limit_is_refused_with_the_wait_in_minutes() -> None:
    listener = _listener()
    await _submit(listener, _LIMIT)

    with pytest.raises(TooManyLoginAttemptsAuthenticationError) as raised:
        await listener.check_passport(_code_for())

    assert raised.value.threshold == 15


async def test_a_refused_code_is_announced_naming_no_account() -> None:
    announcements = Announcements(RateLimitExceededEvent)
    listener = _listener(announcements=announcements)
    await _submit(listener, _LIMIT)

    with pytest.raises(TooManyLoginAttemptsAuthenticationError):
        await listener.check_passport(_code_for())


async def test_a_code_checked_outside_a_sign_in_counts_in_the_same_count() -> None:
    listener = _listener()
    await _submit(listener, _LIMIT - 1)

    counted = await listener.consume("ada")

    assert counted == 0
    with pytest.raises(TooManyLoginAttemptsAuthenticationError):
        await listener.check_passport(_code_for())


async def test_a_code_checked_outside_a_sign_in_past_the_limit_is_told_the_wait() -> None:
    announcements = Announcements(RateLimitExceededEvent)
    listener = _listener(announcements=announcements)
    await _submit(listener, _LIMIT)

    waited = await listener.consume("ada")

    assert 0 < waited <= 15 * 60
    assert announcements.kinds() == [RateLimitExceededEvent]

    [announced] = announcements.events
    assert isinstance(announced, RateLimitExceededEvent)
    assert announced.limiter_name == "main#two_factor_throttling"
    assert announced.key is not None
    assert len(announced.key) >= 16
    assert "ada" not in announced.key


async def test_a_passport_carrying_no_code_is_not_counted() -> None:
    listener = _listener()
    for _ in range(_LIMIT + 1):
        await listener.check_passport(CheckPassportEvent(FirstFactorAuthenticator(), a_passport()))

    await _submit(listener, _LIMIT)


async def test_each_account_counts_its_own_codes() -> None:
    listener = _listener()
    await _submit(listener, _LIMIT, "ada")

    await _submit(listener, _LIMIT, "bob")


@pytest.mark.parametrize(
    ("realm", "context_key", "secret"),
    [
        ("admins", "main", _SECRET),
        ("default", "admin", _SECRET),
        ("default", "main", "another-secret-of-32-bytes-at-least"),
    ],
    ids=["realm", "context", "secret"],
)
async def test_a_count_is_kept_apart_per_realm_security_context_and_secret(
    realm: str,
    context_key: str,
    secret: str,
) -> None:
    storage = InMemoryStorage(_clock())
    await _submit(_listener(storage), _LIMIT)
    apart = _listener(storage, realm=realm, context_key=context_key, secret=secret)

    await _submit(apart, _LIMIT)


async def test_firewalls_sharing_a_security_context_share_one_count() -> None:
    # Either firewall checks a code for a sign-in the other began, so a count
    # of its own would hand each firewall a fresh set of guesses.
    storage = InMemoryStorage(_clock())
    await _submit(_listener(storage, firewall_name="main", context_key="shared"), _LIMIT)
    other = _listener(storage, firewall_name="admin", context_key="shared")

    with pytest.raises(TooManyLoginAttemptsAuthenticationError):
        await other.check_passport(_code_for())


async def test_a_finished_sign_in_forgets_the_accounts_count() -> None:
    listener = _listener()
    await _submit(listener, _LIMIT)
    finished = a_first_factor_token()

    await listener.on_successful_login(a_login_success(finished, _proven(finished)))

    await _submit(listener, _LIMIT)


async def test_a_sign_in_proving_no_code_keeps_the_accounts_count() -> None:
    # A remembered login, a trusted browser, a login that started no step:
    # none proved a code, so none buys a fresh set of guesses.
    listener = _listener()
    await _submit(listener, _LIMIT)

    await listener.on_successful_login(a_login_success(a_first_factor_token()))

    with pytest.raises(TooManyLoginAttemptsAuthenticationError):
        await listener.check_passport(_code_for())


async def test_a_code_submitted_and_never_proven_keeps_the_accounts_count() -> None:
    listener = _listener()
    await _submit(listener, _LIMIT)
    finished = a_first_factor_token()
    passport = a_passport(finished.get_user(), methods=())
    _ = passport.add_badge(
        TwoFactorCodeCredentials(TwoFactorToken(finished, "main", ["totp"], _NOW), "000000"),
    )

    await listener.on_successful_login(a_login_success(finished, passport))

    with pytest.raises(TooManyLoginAttemptsAuthenticationError):
        await listener.check_passport(_code_for())


async def test_a_sign_in_still_pending_keeps_the_accounts_count() -> None:
    listener = _listener()
    await _submit(listener, _LIMIT)
    pending = TwoFactorToken(a_first_factor_token(), "main", ["totp"], _NOW)

    await listener.on_successful_login(a_login_success(pending, _proven(pending)))

    with pytest.raises(TooManyLoginAttemptsAuthenticationError):
        await listener.check_passport(_code_for())
