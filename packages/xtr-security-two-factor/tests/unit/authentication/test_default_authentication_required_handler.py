"""Sending a pending sign-in to the code form, keeping the page it was heading for."""

from __future__ import annotations

import pytest
from xtr_http_message.factory import HttpFactory
from xtr_security_http.http_utils import HttpUtils
from xtr_security_http.util import get_target_path

from tests.support.sign_in import a_first_factor_token
from tests.support.submissions import a_submission, in_a_session
from xtr_security_two_factor.authentication.default_authentication_required_handler import (
    DefaultAuthenticationRequiredHandler,
)

pytestmark = pytest.mark.anyio


def _handler() -> DefaultAuthenticationRequiredHandler:
    return DefaultAuthenticationRequiredHandler(
        HttpUtils(HttpFactory()),
        "main",
        auth_form_path="/2fa",
        check_path="/2fa_check",
    )


async def test_it_redirects_to_the_code_form() -> None:
    request, _ = in_a_session(a_submission("/account", method="GET"))

    response = await _handler().on_authentication_required(request, a_first_factor_token())

    assert response.get_status_code() == 302
    assert response.get_header_line("Location") == "/2fa"


async def test_the_page_a_get_asked_for_is_kept_for_the_return_trip() -> None:
    request, session = in_a_session(a_submission("/account", method="GET"))

    _ = await _handler().on_authentication_required(request, a_first_factor_token())

    assert await get_target_path(session, "main") == "https://testserver/account"


async def test_a_submitted_form_is_not_kept() -> None:
    request, session = in_a_session(a_submission("/account", method="POST"))

    _ = await _handler().on_authentication_required(request, a_first_factor_token())

    assert await get_target_path(session, "main") is None


async def test_a_background_request_is_not_kept() -> None:
    request, session = in_a_session(
        a_submission("/account", method="GET", headers={"X-Requested-With": "XMLHttpRequest"}),
    )

    _ = await _handler().on_authentication_required(request, a_first_factor_token())

    assert await get_target_path(session, "main") is None


async def test_the_check_path_is_not_kept() -> None:
    request, session = in_a_session(a_submission("/2fa_check", method="GET"))

    _ = await _handler().on_authentication_required(request, a_first_factor_token())

    assert await get_target_path(session, "main") is None


async def test_a_request_without_a_session_is_still_sent_to_the_form() -> None:
    response = await _handler().on_authentication_required(
        a_submission("/account", method="GET"),
        a_first_factor_token(),
    )

    assert response.get_header_line("Location") == "/2fa"
