"""The bench passkey route tests run on."""

from __future__ import annotations

import pytest
from xtr_security_core.authentication.token.remember_me_token import RememberMeToken
from xtr_security_core.user.in_memory_user import InMemoryUser
from xtr_security_http.authentication.factor_change_standing import FactorChangeStanding
from xtr_security_http.parked_session import parked_session_of

from tests.support.passkey_routes import PasskeyRoutes, StandingGuard, answered
from xtr_security_webauthn.authentication.token.webauthn_token_attributes import (
    WebauthnTokenAttributes,
)

pytestmark = pytest.mark.anyio


async def test_the_standing_guard_answers_the_standing_set_and_records_the_ask() -> None:
    guard = StandingGuard(FactorChangeStanding.SECOND_FACTOR_REQUIRED)
    user = InMemoryUser("ada")

    standing = await guard.standing(RememberMeToken(user, "main"), user, "main", "default")

    assert standing is FactorChangeStanding.SECOND_FACTOR_REQUIRED
    assert guard.asked == [("ada", "main", "default")]


def test_a_sign_in_is_stored_and_carries_the_passkey_it_used() -> None:
    routes = PasskeyRoutes()

    token = routes.sign_in(credential_id=b"\x01" * 16)

    assert routes.token_storage.get_token() is token
    assert token.get_attribute(WebauthnTokenAttributes.CREDENTIAL_ID) == "AQEBAQEBAQEBAQEBAQEBAQ"
    assert isinstance(routes.sign_in(remembered=True), RememberMeToken)


async def test_a_request_is_of_the_session_and_posts_its_body() -> None:
    routes = PasskeyRoutes()

    request = routes.request({"label": "Laptop"})

    assert parked_session_of(request) is routes.session
    assert await request.get_body().get_contents() == b'{"label": "Laptop"}'


async def test_an_answer_reads_back_as_its_status_and_document() -> None:
    response = PasskeyRoutes.response().with_status(201)

    assert await answered(response) == (201, {})


def test_the_services_are_built_over_the_bench() -> None:
    routes = PasskeyRoutes(firewall=None, password="x")

    assert routes.registration_controller() is not None
    assert routes.passkey_controller() is not None
    assert routes.user.get_password() == "x"
