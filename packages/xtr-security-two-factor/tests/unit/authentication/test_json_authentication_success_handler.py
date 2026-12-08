"""Telling a client speaking JSON that its sign-in is finished."""

from __future__ import annotations

import json

import pytest
from xtr_http_message.factory import HttpFactory

from tests.support.sign_in import a_first_factor_token
from tests.support.submissions import JSON, a_submission
from xtr_security_two_factor.authentication.json_authentication_success_handler import (
    JsonAuthenticationSuccessHandler,
)

pytestmark = pytest.mark.anyio


async def test_it_answers_that_the_second_step_is_complete() -> None:
    response = await JsonAuthenticationSuccessHandler(HttpFactory()).on_authentication_success(
        a_submission(media_type=JSON),
        a_first_factor_token(),
    )

    assert response.get_status_code() == 200
    assert json.loads(await response.get_body().get_contents()) == {"two_factor_complete": True}
