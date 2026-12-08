"""What answers a pending sign-in that still owes a code."""

from __future__ import annotations

import pytest
from xtr_http_message.factory import HttpFactory
from xtr_security_http.http_utils import HttpUtils

from xtr_security_two_factor.authentication.authentication_required_handler_interface import (
    AuthenticationRequiredHandlerInterface,
)
from xtr_security_two_factor.authentication.default_authentication_required_handler import (
    DefaultAuthenticationRequiredHandler,
)
from xtr_security_two_factor.authentication.json_authentication_required_handler import (
    JsonAuthenticationRequiredHandler,
)


@pytest.mark.parametrize(
    "handler",
    [
        DefaultAuthenticationRequiredHandler(
            HttpUtils(HttpFactory()),
            "main",
            auth_form_path="/2fa",
            check_path="/2fa_check",
        ),
        JsonAuthenticationRequiredHandler(HttpFactory()),
    ],
    ids=["redirecting", "json"],
)
def test_the_shipped_handlers_answer_to_it(handler: object) -> None:
    assert isinstance(handler, AuthenticationRequiredHandlerInterface)


def test_an_object_answering_nothing_does_not() -> None:
    assert not isinstance(object(), AuthenticationRequiredHandlerInterface)
