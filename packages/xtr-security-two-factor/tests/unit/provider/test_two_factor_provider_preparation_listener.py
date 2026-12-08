"""Hearing the moments of a firewall's second step that ask for a provider to be prepared."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest
from xtr_security_http.event.login_success_event import LoginSuccessEvent
from xtr_security_http.security_request_attributes import SecurityRequestAttributes

from tests.support.logins import a_login_success
from tests.support.sign_in import a_first_factor_token, a_request
from xtr_security_two_factor.authentication.token.two_factor_token import TwoFactorToken
from xtr_security_two_factor.event import (
    TwoFactorAuthenticationFormEvent,
    TwoFactorAuthenticationRequiredEvent,
)
from xtr_security_two_factor.provider._preparation_asks import (
    AskedPreparation,
    take_asked_preparation,
)
from xtr_security_two_factor.provider.two_factor_provider_preparation_listener import (
    TwoFactorProviderPreparationListener,
)

if TYPE_CHECKING:
    from xtr_http_message_contracts import ServerRequestInterface


def _pending(firewall_name: str = "main") -> TwoFactorToken:
    return TwoFactorToken(a_first_factor_token(), firewall_name, ["totp"], 1_700_000_000)


def _request(bag: dict[str, object]) -> ServerRequestInterface:
    return a_request().with_attribute(SecurityRequestAttributes.STATE_BAG, bag)


def _asked_token(bag: dict[str, object]) -> object:
    """Return the pending token the request asked to prepare, or ``None``."""
    asked = take_asked_preparation(bag)
    return None if asked is None else asked.token


def _listener(
    *,
    prepare_on_login: bool = False,
    prepare_on_access_denied: bool = False,
    realm: str = "default",
) -> TwoFactorProviderPreparationListener:
    return TwoFactorProviderPreparationListener(
        "main",
        realm=realm,
        prepare_on_login=prepare_on_login,
        prepare_on_access_denied=prepare_on_access_denied,
    )


def test_it_hears_a_login_the_form_shown_and_a_sign_in_sent_to_it() -> None:
    assert TwoFactorProviderPreparationListener.get_subscribed_events() == {
        LoginSuccessEvent: "on_login",
        TwoFactorAuthenticationFormEvent: "on_two_factor_form",
        TwoFactorAuthenticationRequiredEvent: "on_access_denied",
    }


def test_the_form_shown_asks_for_its_provider() -> None:
    bag: dict[str, object] = {}
    pending = _pending()

    _listener().on_two_factor_form(TwoFactorAuthenticationFormEvent(_request(bag), pending, "main"))

    assert _asked_token(bag) is pending


def test_the_ask_carries_the_firewalls_realm() -> None:
    bag: dict[str, object] = {}
    pending = _pending()

    _listener(realm="staff").on_two_factor_form(
        TwoFactorAuthenticationFormEvent(_request(bag), pending, "main"),
    )

    assert take_asked_preparation(bag) == AskedPreparation(pending, "staff")


def test_another_firewalls_form_asks_for_nothing() -> None:
    bag: dict[str, object] = {}

    _listener().on_two_factor_form(
        TwoFactorAuthenticationFormEvent(_request(bag), _pending("admin"), "admin"),
    )

    assert take_asked_preparation(bag) is None


def test_its_form_asks_for_a_sign_in_a_firewall_sharing_its_context_began() -> None:
    bag: dict[str, object] = {}
    pending = _pending("admin")

    _listener().on_two_factor_form(TwoFactorAuthenticationFormEvent(_request(bag), pending, "main"))

    assert _asked_token(bag) is pending


def test_a_login_leaving_a_sign_in_pending_asks_for_its_provider_when_told_to() -> None:
    bag: dict[str, object] = {}
    pending = _pending()

    _listener(prepare_on_login=True).on_login(a_login_success(pending, request=_request(bag)))

    assert _asked_token(bag) is pending


def test_a_login_asks_for_nothing_unless_told_to() -> None:
    bag: dict[str, object] = {}

    _listener().on_login(a_login_success(_pending(), request=_request(bag)))

    assert take_asked_preparation(bag) is None


def test_a_finished_login_asks_for_nothing() -> None:
    bag: dict[str, object] = {}

    _listener(prepare_on_login=True).on_login(
        a_login_success(a_first_factor_token(), request=_request(bag)),
    )

    assert take_asked_preparation(bag) is None


@pytest.mark.parametrize(("told", "asked"), [(True, True), (False, False)])
def test_a_sign_in_sent_to_the_form_asks_for_its_provider_when_told_to(
    told: bool,
    asked: bool,
) -> None:
    bag: dict[str, object] = {}
    pending = _pending()

    _listener(prepare_on_access_denied=told).on_access_denied(
        TwoFactorAuthenticationRequiredEvent(_request(bag), pending, "main"),
    )

    assert (_asked_token(bag) is pending) is asked
