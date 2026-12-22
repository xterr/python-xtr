"""Sending a finished sign-in where it was heading."""

from __future__ import annotations

import pytest
from xtr_http_message.factory import HttpFactory
from xtr_security_http.http_utils import HttpUtils
from xtr_security_http.security_request_attributes import SecurityRequestAttributes
from xtr_security_http.util import get_target_path, save_target_path

from tests.support.sign_in import a_first_factor_token
from tests.support.submissions import a_submission, in_a_session
from xtr_security_two_factor.authentication.default_authentication_success_handler import (
    DefaultAuthenticationSuccessHandler,
)

pytestmark = pytest.mark.anyio


def _handler(
    *,
    always_use_default_target_path: bool = False,
) -> DefaultAuthenticationSuccessHandler:
    return DefaultAuthenticationSuccessHandler(
        HttpUtils(HttpFactory()),
        "main",
        default_target_path="/home",
        always_use_default_target_path=always_use_default_target_path,
    )


async def test_a_sign_in_heading_nowhere_goes_to_the_default_target() -> None:
    request, _ = in_a_session(a_submission())

    response = await _handler().on_authentication_success(request, a_first_factor_token())

    assert response.get_status_code() == 302
    assert response.get_header_line("Location") == "/home"


async def test_a_sign_in_goes_to_the_page_it_was_heading_for() -> None:
    request, session = in_a_session(a_submission())
    await save_target_path(session, "main", "https://testserver/account")

    response = await _handler().on_authentication_success(request, a_first_factor_token())

    assert response.get_header_line("Location") == "https://testserver/account"


async def test_the_page_it_was_heading_for_is_returned_to_once() -> None:
    request, session = in_a_session(a_submission())
    await save_target_path(session, "main", "https://testserver/account")

    _ = await _handler().on_authentication_success(request, a_first_factor_token())

    assert await get_target_path(session, "main") is None


async def test_a_kept_page_of_another_origin_is_dropped_for_the_default_target() -> None:
    request, session = in_a_session(a_submission())
    await save_target_path(session, "main", "https://evil.example/phish")

    response = await _handler().on_authentication_success(request, a_first_factor_token())

    assert response.get_header_line("Location") == "/home"
    assert await get_target_path(session, "main") is None


async def test_the_default_target_wins_when_told_to() -> None:
    request, session = in_a_session(a_submission())
    await save_target_path(session, "main", "https://testserver/account")

    response = await _handler(always_use_default_target_path=True).on_authentication_success(
        request,
        a_first_factor_token(),
    )

    assert response.get_header_line("Location") == "/home"


async def test_the_last_error_of_the_form_is_dropped() -> None:
    request, session = in_a_session(a_submission())
    await session.set(SecurityRequestAttributes.AUTHENTICATION_ERROR, {"v": 1})

    _ = await _handler().on_authentication_success(request, a_first_factor_token())

    assert not await session.has(SecurityRequestAttributes.AUTHENTICATION_ERROR)


async def test_a_sign_in_without_a_session_goes_to_the_default_target() -> None:
    response = await _handler().on_authentication_success(a_submission(), a_first_factor_token())

    assert response.get_header_line("Location") == "/home"
