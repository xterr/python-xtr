"""Sending a code that failed back to the code form."""

from __future__ import annotations

import pytest
from xtr_http_message.factory import HttpFactory
from xtr_security_http.http_utils import HttpUtils
from xtr_security_http.security_request_attributes import SecurityRequestAttributes
from xtr_security_http.session.authentication_error_serializer import (
    authentication_error_to_session,
)

from tests.support.submissions import a_submission, in_a_session
from xtr_security_two_factor.authentication.default_authentication_failure_handler import (
    DefaultAuthenticationFailureHandler,
)
from xtr_security_two_factor.exception import InvalidTwoFactorCodeError

pytestmark = pytest.mark.anyio


def _handler() -> DefaultAuthenticationFailureHandler:
    return DefaultAuthenticationFailureHandler(HttpUtils(HttpFactory()), auth_form_path="/2fa")


async def test_it_redirects_back_to_the_code_form() -> None:
    request, _ = in_a_session(a_submission())

    response = await _handler().on_authentication_failure(request, InvalidTwoFactorCodeError())

    assert response.get_status_code() == 302
    assert response.get_header_line("Location") == "/2fa"


async def test_the_error_is_kept_for_the_form_without_its_internal_message() -> None:
    request, session = in_a_session(a_submission())
    error = InvalidTwoFactorCodeError("The code for totp was wrong.")

    _ = await _handler().on_authentication_failure(request, error)

    assert await session.get(SecurityRequestAttributes.AUTHENTICATION_ERROR) == (
        authentication_error_to_session(error)
    )


async def test_a_request_without_a_session_is_still_sent_back() -> None:
    response = await _handler().on_authentication_failure(
        a_submission(),
        InvalidTwoFactorCodeError(),
    )

    assert response.get_header_line("Location") == "/2fa"
