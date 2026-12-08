"""Telling a client speaking JSON that a code is still owed, and for which providers."""

from __future__ import annotations

import json

import pytest
from xtr_http_message.factory import HttpFactory

from tests.support.sign_in import a_first_factor_token
from tests.support.submissions import JSON, a_submission
from xtr_security_two_factor.authentication.json_authentication_required_handler import (
    JsonAuthenticationRequiredHandler,
)
from xtr_security_two_factor.authentication.token.two_factor_token import TwoFactorToken

pytestmark = pytest.mark.anyio


async def test_it_answers_that_a_code_is_required() -> None:
    pending = TwoFactorToken(a_first_factor_token(), "main", ["totp"], 1_700_000_000)

    response = await JsonAuthenticationRequiredHandler(HttpFactory()).on_authentication_required(
        a_submission(media_type=JSON),
        pending,
    )

    assert response.get_status_code() == 401
    assert json.loads(await response.get_body().get_contents())["error"] == "two_factor_required"


async def test_it_names_the_providers_still_owed_the_current_one_first() -> None:
    pending = TwoFactorToken(a_first_factor_token(), "main", ["totp", "email"], 1_700_000_000)
    pending.prefer_two_factor_provider("email")

    response = await JsonAuthenticationRequiredHandler(HttpFactory()).on_authentication_required(
        a_submission(media_type=JSON),
        pending,
    )

    assert json.loads(await response.get_body().get_contents())["providers"] == [
        "email",
        "totp",
    ]


async def test_a_token_waiting_on_no_provider_names_none() -> None:
    response = await JsonAuthenticationRequiredHandler(HttpFactory()).on_authentication_required(
        a_submission(media_type=JSON),
        a_first_factor_token(),
    )

    assert json.loads(await response.get_body().get_contents())["providers"] == []
