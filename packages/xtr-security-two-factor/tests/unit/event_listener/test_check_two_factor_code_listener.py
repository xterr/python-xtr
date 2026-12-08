"""Proving a submitted code with the provider a pending sign-in asks for now."""

from __future__ import annotations

from typing import TYPE_CHECKING, final, override

import pytest
from xtr_security_core.exception import AuthenticationError
from xtr_security_http.authenticator.passport.badge.authentication_method_badge import (
    AuthenticationMethodBadge,
)
from xtr_security_http.event.check_passport_event import CheckPassportEvent

from tests.support.announcements import Announcements
from tests.support.logins import FirstFactorAuthenticator
from tests.support.providers import CODE, FakeProvider, a_registry
from tests.support.sign_in import a_first_factor_token, a_passport
from xtr_security_two_factor.authentication.token.two_factor_token import TwoFactorToken
from xtr_security_two_factor.authenticator.passport.credentials.two_factor_code_credentials import (
    TwoFactorCodeCredentials,
)
from xtr_security_two_factor.event import (
    TwoFactorCodeCheckEvent,
    TwoFactorCodeInvalidEvent,
    TwoFactorCodeReusedEvent,
    TwoFactorCodeValidEvent,
)
from xtr_security_two_factor.event_listener.check_two_factor_code_listener import (
    CheckTwoFactorCodeListener,
)
from xtr_security_two_factor.exception import (
    InvalidTwoFactorCodeError,
    ReusedTwoFactorCodeError,
    TwoFactorProviderMethodMismatchError,
    TwoFactorProviderNotFoundError,
)
from xtr_security_two_factor.provider.two_factor_provider_registry import (
    TwoFactorProviderRegistry,
)

if TYPE_CHECKING:
    from collections.abc import Mapping, Sequence

    from xtr_security_core.user.user_interface import UserInterface
    from xtr_security_http.authenticator.passport.passport import Passport

    from xtr_security_two_factor.provider.two_factor_provider_interface import (
        TwoFactorProviderInterface,
    )

pytestmark = pytest.mark.anyio


@final
class _SpentCodes:
    """A provider every code of which was accepted before."""

    async def begin_authentication(self, context: object) -> bool:
        del context
        return True

    def needs_preparation(self) -> bool:
        return False

    async def prepare_authentication(self, user: UserInterface, realm: str) -> None:
        del user, realm

    async def validate_authentication_code(
        self,
        user: UserInterface,
        authentication_code: str,
        realm: str,
    ) -> bool:
        del user, authentication_code, realm
        raise ReusedTwoFactorCodeError("spent")

    def get_authentication_method(self) -> str:
        return "otp"

    @override
    def __repr__(self) -> str:
        return "_SpentCodes()"


def _announcements() -> Announcements:
    return Announcements(
        TwoFactorCodeCheckEvent,
        TwoFactorCodeValidEvent,
        TwoFactorCodeInvalidEvent,
        TwoFactorCodeReusedEvent,
    )


def _listener(
    providers: Mapping[str, TwoFactorProviderInterface] | None = None,
    announcements: Announcements | None = None,
    realm: str = "default",
) -> CheckTwoFactorCodeListener:
    return CheckTwoFactorCodeListener(
        a_registry(providers if providers is not None else {"totp": FakeProvider()}),
        (announcements if announcements is not None else _announcements()).dispatcher,
        realm=realm,
    )


def _pending(provider_names: Sequence[str] = ("totp",), *, prepared: bool = True) -> TwoFactorToken:
    pending = TwoFactorToken(a_first_factor_token(), "main", provider_names, 1_700_000_000)
    if prepared:
        for provider_name in provider_names:
            pending.set_two_factor_provider_prepared(provider_name)
    return pending


def _submitted(pending: TwoFactorToken, code: str = CODE) -> tuple[Passport, CheckPassportEvent]:
    """Return a passport carrying ``code`` for ``pending``, and the check it is announced to."""
    passport = a_passport(pending.get_user(), methods=())
    _ = passport.add_badge(TwoFactorCodeCredentials(pending, code))
    return passport, CheckPassportEvent(FirstFactorAuthenticator(), passport)


def _credentials_of(passport: Passport) -> TwoFactorCodeCredentials:
    credentials = passport.get_badge(TwoFactorCodeCredentials)
    assert credentials is not None
    return credentials


def test_it_checks_a_code_after_every_check_of_the_family() -> None:
    assert CheckTwoFactorCodeListener.get_subscribed_events() == {
        CheckPassportEvent: ("check_passport", 48),
    }


async def test_a_right_code_is_checked_with_the_provider_asked_for_now() -> None:
    asked, other = FakeProvider(), FakeProvider()
    _, event = _submitted(_pending(("totp", "email")))

    await _listener({"totp": asked, "email": other}).check_passport(event)

    assert (asked.checked, other.checked) == ([("ada", CODE)], [])


async def test_a_right_code_leaves_the_provider_for_the_login_to_record() -> None:
    pending = _pending(("totp", "email"))
    _, event = _submitted(pending)

    await _listener({"totp": FakeProvider(), "email": FakeProvider()}).check_passport(event)

    assert pending.get_two_factor_providers() == ("totp", "email")


async def test_a_right_code_is_resolved() -> None:
    passport, event = _submitted(_pending())

    await _listener().check_passport(event)

    assert _credentials_of(passport).is_resolved()


async def test_a_right_code_states_the_method_its_proof_is_recorded_under() -> None:
    passport, event = _submitted(_pending())

    await _listener({"totp": FakeProvider(method="hwk")}).check_passport(event)

    badge = passport.get_badge(AuthenticationMethodBadge)
    assert badge is not None
    assert badge.get_methods() == ("hwk",)


async def test_the_code_is_checked_for_the_pending_sign_ins_user() -> None:
    provider = FakeProvider()
    _, event = _submitted(_pending())

    await _listener({"totp": provider}).check_passport(event)

    assert provider.checked == [("ada", CODE)]


async def test_a_provider_recording_another_method_fails_the_step_unchecked() -> None:
    provider = FakeProvider(method="otp")
    passport, event = _submitted(_pending())
    listener = CheckTwoFactorCodeListener(
        TwoFactorProviderRegistry({"totp": provider}, declared_methods={"totp": "hwk"}),
        _announcements().dispatcher,
    )

    with pytest.raises(TwoFactorProviderMethodMismatchError) as refused:
        await listener.check_passport(event)

    assert isinstance(refused.value, AuthenticationError)
    assert (refused.value.declared_method, refused.value.actual_method) == ("hwk", "otp")
    assert provider.checked == []
    assert not _credentials_of(passport).is_resolved()


async def test_the_code_is_checked_in_the_firewalls_realm() -> None:
    provider = FakeProvider()
    _, event = _submitted(_pending())

    await _listener({"totp": provider}, realm="staff").check_passport(event)

    assert provider.realms == ["staff"]


async def test_a_right_code_is_announced_checked_then_valid() -> None:
    announcements = _announcements()
    pending = _pending()
    _, event = _submitted(pending)

    await _listener(announcements=announcements).check_passport(event)

    user = pending.get_user()
    assert user is not None
    assert announcements.events == [
        TwoFactorCodeCheckEvent(user, CODE, "main"),
        TwoFactorCodeValidEvent(user, CODE, "main"),
    ]


async def test_a_wrong_code_fails_the_sign_in() -> None:
    _, event = _submitted(_pending(), "000000")

    with pytest.raises(InvalidTwoFactorCodeError):
        await _listener().check_passport(event)


async def test_a_wrong_code_leaves_the_provider_owed() -> None:
    pending = _pending()
    passport, event = _submitted(pending, "000000")

    with pytest.raises(InvalidTwoFactorCodeError):
        await _listener().check_passport(event)

    assert pending.get_two_factor_providers() == ("totp",)
    assert not _credentials_of(passport).is_resolved()


async def test_a_wrong_code_is_announced_checked_then_invalid() -> None:
    announcements = _announcements()
    _, event = _submitted(_pending(), "000000")

    with pytest.raises(InvalidTwoFactorCodeError):
        await _listener(announcements=announcements).check_passport(event)

    assert announcements.kinds() == [TwoFactorCodeCheckEvent, TwoFactorCodeInvalidEvent]


async def test_a_code_accepted_before_fails_the_sign_in_as_reused() -> None:
    _, event = _submitted(_pending())

    with pytest.raises(ReusedTwoFactorCodeError):
        await _listener({"totp": _SpentCodes()}).check_passport(event)


async def test_a_code_accepted_before_is_announced_checked_then_reused() -> None:
    announcements = _announcements()
    pending = _pending()
    _, event = _submitted(pending)

    with pytest.raises(ReusedTwoFactorCodeError):
        await _listener({"totp": _SpentCodes()}, announcements).check_passport(event)

    user = pending.get_user()
    assert user is not None
    assert announcements.events == [
        TwoFactorCodeCheckEvent(user, CODE, "main"),
        TwoFactorCodeReusedEvent(user, CODE, "main"),
    ]


async def test_a_provider_no_longer_registered_fails_the_sign_in_naming_it() -> None:
    _, event = _submitted(_pending(("sms",)))

    with pytest.raises(TwoFactorProviderNotFoundError) as raised:
        await _listener({"totp": FakeProvider()}).check_passport(event)

    assert raised.value.provider_name == "sms"


async def test_a_provider_never_prepared_is_not_asked() -> None:
    provider = FakeProvider(preparation=True)
    _, event = _submitted(_pending(prepared=False))

    with pytest.raises(AuthenticationError, match="never prepared"):
        await _listener({"totp": provider}).check_passport(event)

    assert provider.checked == []


async def test_a_sign_in_owing_no_provider_fails() -> None:
    _, event = _submitted(_pending(()))

    with pytest.raises(AuthenticationError, match="no two-factor provider"):
        await _listener().check_passport(event)


async def test_a_code_another_check_proved_is_left_alone() -> None:
    provider = FakeProvider()
    passport, event = _submitted(_pending())
    _credentials_of(passport).mark_resolved()

    await _listener({"totp": provider}).check_passport(event)

    assert provider.checked == []


async def test_a_passport_carrying_no_code_is_left_alone() -> None:
    provider = FakeProvider()

    await _listener({"totp": provider}).check_passport(
        CheckPassportEvent(FirstFactorAuthenticator(), a_passport()),
    )

    assert provider.checked == []
