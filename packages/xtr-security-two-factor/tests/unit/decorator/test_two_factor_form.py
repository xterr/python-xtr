"""The marker that injects what the code form of a pending sign-in is rendered from."""

from __future__ import annotations

from typing import TYPE_CHECKING, cast

import pytest
from fastapi.params import Depends as DependsParam
from starlette.requests import Request
from xtr_security_core.exception import AccessDeniedError
from xtr_security_http.security_request_attributes import SecurityRequestAttributes
from xtr_security_http.session.authentication_error_serializer import (
    authentication_error_to_session,
)

from tests.support.sign_in import a_first_factor_token, a_request
from tests.support.submissions import in_a_session
from xtr_security_two_factor._parked_sign_in import ParkedSignIn, park_sign_in
from xtr_security_two_factor.authentication.token.two_factor_token import TwoFactorToken
from xtr_security_two_factor.decorator.two_factor_form import (
    TwoFactorForm,
    two_factor_form_context_of,
)
from xtr_security_two_factor.decorator.two_factor_form_context import TwoFactorFormContext
from xtr_security_two_factor.exception import InvalidTwoFactorCodeError

if TYPE_CHECKING:
    from collections.abc import MutableMapping

    from xtr_http_message_contracts import ServerRequestInterface

pytestmark = pytest.mark.anyio

#: The form the second step parks for the pending sign-ins of these tests.
_FORM = TwoFactorFormContext(
    firewall_name="main",
    provider_name="totp",
    other_provider_names=("backup_code",),
    auth_code_parameter_name="_auth_code",
    trusted_parameter_name="_trusted",
    csrf_parameter_name="_csrf_token",
    csrf_token_id=None,
    check_path="/2fa_check",
    logout_path="/logout",
)


def _parked_on(bag: MutableMapping[str, object]) -> None:
    pending = TwoFactorToken(a_first_factor_token(), "main", ["totp", "backup_code"], 1_700_000_000)
    park_sign_in(bag, ParkedSignIn(pending, _FORM, realm="default", auth_form_path="/2fa"))


def _bag_of(request: ServerRequestInterface) -> MutableMapping[str, object]:
    bag = request.get_attribute(SecurityRequestAttributes.STATE_BAG)
    assert isinstance(bag, dict)
    return cast("dict[str, object]", bag)


async def test_the_form_parked_for_the_pending_sign_in_is_read() -> None:
    request, _ = in_a_session(a_request("/2fa"))
    _parked_on(_bag_of(request))

    assert await two_factor_form_context_of(request) == _FORM


async def test_the_error_the_last_code_failed_with_is_read_with_it() -> None:
    request, session = in_a_session(a_request("/2fa"))
    _parked_on(_bag_of(request))
    await session.set(
        SecurityRequestAttributes.AUTHENTICATION_ERROR,
        authentication_error_to_session(InvalidTwoFactorCodeError()),
    )

    form = await two_factor_form_context_of(request)

    assert isinstance(form.error, InvalidTwoFactorCodeError)


async def test_the_error_is_shown_once() -> None:
    request, session = in_a_session(a_request("/2fa"))
    _parked_on(_bag_of(request))
    await session.set(
        SecurityRequestAttributes.AUTHENTICATION_ERROR,
        authentication_error_to_session(InvalidTwoFactorCodeError()),
    )

    _ = await two_factor_form_context_of(request)

    assert not await session.has(SecurityRequestAttributes.AUTHENTICATION_ERROR)


async def test_a_request_no_pending_sign_in_made_is_refused() -> None:
    request, _ = in_a_session(a_request("/2fa"))

    with pytest.raises(AccessDeniedError):
        _ = await two_factor_form_context_of(request)


async def test_a_request_with_no_state_is_refused() -> None:
    with pytest.raises(AccessDeniedError):
        _ = await two_factor_form_context_of(a_request("/2fa"))


def test_the_marker_is_a_dependency_of_the_route() -> None:
    assert isinstance(TwoFactorForm(), DependsParam)


async def test_the_marker_reads_the_form_off_the_connections_state() -> None:
    bag: dict[str, object] = {}
    _parked_on(bag)
    connection = Request({"type": "http", "method": "GET", "path": "/2fa", "state": bag})

    form = await TwoFactorForm()._resolve(connection, a_request("/2fa"))

    assert form == _FORM


async def test_the_marker_refuses_a_connection_with_no_state() -> None:
    connection = Request({"type": "http", "method": "GET", "path": "/2fa"})

    with pytest.raises(AccessDeniedError):
        _ = await TwoFactorForm()._resolve(connection, a_request("/2fa"))
