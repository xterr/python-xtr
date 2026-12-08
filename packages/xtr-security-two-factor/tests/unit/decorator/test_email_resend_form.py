"""The marker that injects what a code page offers the emailed code again from."""

from __future__ import annotations

from collections.abc import MutableMapping
from typing import TYPE_CHECKING, cast

import pytest
from fastapi import APIRouter, FastAPI
from fastapi.params import Depends as DependsParam
from starlette.requests import Request
from xtr_security_core.exception import AccessDeniedError
from xtr_security_http.security_request_attributes import SecurityRequestAttributes

from tests.support.emails import Sending, sending
from tests.support.models import EARLIER, an_email_credential
from tests.support.sign_in import a_first_factor_token, a_request, a_user
from tests.support.submissions import in_a_session
from tests.support.wiring import OneServiceLocator, an_empty_locator
from xtr_security_two_factor._parked_sign_in import ParkedSignIn, park_sign_in
from xtr_security_two_factor.authentication.token.two_factor_token import TwoFactorToken
from xtr_security_two_factor.decorator.email_resend_context import EmailResendContext
from xtr_security_two_factor.decorator.email_resend_form import (
    EmailResendForm,
    email_resend_context_of,
)
from xtr_security_two_factor.decorator.two_factor_form_context import TwoFactorFormContext
from xtr_security_two_factor.email._send_notices import note_resent, note_send_failed
from xtr_security_two_factor.email.email_code_resender import EmailCodeResender
from xtr_security_two_factor.repository.in_memory.email_credential_repository import (
    EmailCredentialRepository,
)
from xtr_security_two_factor.routing import two_factor_routes

if TYPE_CHECKING:
    from collections.abc import Sequence

    from xtr_http_foundation import Session
    from xtr_http_message_contracts import ServerRequestInterface

pytestmark = pytest.mark.anyio

_FORM = TwoFactorFormContext(
    firewall_name="main",
    provider_name="email",
    other_provider_names=("totp",),
    auth_code_parameter_name="_auth_code",
    trusted_parameter_name="_trusted",
    csrf_parameter_name="_token",
    csrf_token_id="two_factor",
    check_path="/2fa_check",
    logout_path="/logout",
)


def _parked_on(bag: MutableMapping[str, object], providers: Sequence[str]) -> None:
    pending = TwoFactorToken(a_first_factor_token(), "main", list(providers), 1_700_000_000)
    park_sign_in(bag, ParkedSignIn(pending, _FORM, realm="default", auth_form_path="/2fa"))


def _pending_request(
    providers: Sequence[str] = ("email", "totp"),
) -> tuple[ServerRequestInterface, Session]:
    request, session = in_a_session(a_request("/2fa"))
    bag = request.get_attribute(SecurityRequestAttributes.STATE_BAG)
    assert isinstance(bag, MutableMapping)
    _parked_on(cast("MutableMapping[str, object]", bag), providers)
    return request, session


async def _resender(sent: Sending) -> EmailCodeResender:
    credentials = EmailCredentialRepository()
    await credentials.save(an_email_credential(recipient="ada@example.com", confirmed_at=EARLIER))
    return EmailCodeResender(credentials, sent.generator())


async def test_the_route_asking_again_is_offered_with_the_address_masked() -> None:
    sent = sending()
    request, _ = _pending_request()

    context = await email_resend_context_of(
        request,
        await _resender(sent),
        resend_path="/2fa/email/resend",
    )

    assert context == EmailResendContext(
        path="/2fa/email/resend",
        recipient="a***@e***.com",
        csrf_token_id="two_factor",
        csrf_parameter_name="_token",
    )


async def test_the_wait_since_the_last_code_is_told() -> None:
    sent = sending()
    resender = await _resender(sent)
    request, _ = _pending_request()
    _ = await resender.resend(a_user(), "default")
    sent.clock.sleep(25)

    context = await email_resend_context_of(request, resender, resend_path="/r")

    assert context.available_in == 35


async def test_a_limits_wait_is_told_by_the_sender() -> None:
    sent = sending(send_limit=1)
    resender = await _resender(sent)
    request, _ = _pending_request()
    _ = await resender.resend(a_user(), "default")
    sent.clock.sleep(600)

    context = await email_resend_context_of(request, resender, resend_path="/r")

    assert context.available_in == 3000


async def test_a_code_sent_again_is_told_once() -> None:
    sent = sending()
    resender = await _resender(sent)
    request, session = _pending_request()
    await note_resent(session)

    first = await email_resend_context_of(request, resender, resend_path="/r")
    again = await email_resend_context_of(request, resender, resend_path="/r")

    assert (first.resent, again.resent) == (True, False)


async def test_a_code_the_mailer_could_not_send_is_told_until_one_goes_out() -> None:
    sent = sending()
    resender = await _resender(sent)
    request, session = _pending_request()
    await note_send_failed(session)

    first = await email_resend_context_of(request, resender, resend_path="/r")
    again = await email_resend_context_of(request, resender, resend_path="/r")

    assert (first.send_failed, again.send_failed) == (True, True)


async def test_a_route_no_routes_file_includes_is_offered_as_none() -> None:
    sent = sending()
    request, _ = _pending_request()

    context = await email_resend_context_of(
        request,
        await _resender(sent),
        resend_path=None,
    )

    assert context.path is None
    assert context.recipient == "a***@e***.com"


async def test_a_sign_in_owing_no_emailed_code_is_offered_nothing() -> None:
    sent = sending()
    request, _ = _pending_request(providers=("totp",))

    context = await email_resend_context_of(
        request,
        await _resender(sent),
        resend_path="/r",
    )

    assert (context.path, context.recipient) == (None, None)


async def test_a_sign_in_asked_for_another_providers_code_now_is_offered_nothing() -> None:
    sent = sending()
    request, session = _pending_request(providers=("totp", "email"))
    await note_send_failed(session)

    context = await email_resend_context_of(request, await _resender(sent), resend_path="/r")

    assert (context.path, context.recipient, context.send_failed) == (None, None, False)


async def test_a_deployment_sending_no_code_by_email_offers_nothing() -> None:
    request, _ = _pending_request()

    context = await email_resend_context_of(request, None, resend_path="/r")

    assert context == EmailResendContext(
        path=None,
        csrf_token_id="two_factor",
        csrf_parameter_name="_token",
    )


async def test_a_request_carrying_no_pending_sign_in_is_refused() -> None:
    request, _ = in_a_session(a_request("/2fa"))

    with pytest.raises(AccessDeniedError):
        _ = await email_resend_context_of(request, None, resend_path=None)


def test_the_marker_is_a_dependency_of_the_route() -> None:
    assert isinstance(EmailResendForm(), DependsParam)


async def test_the_marker_finds_the_route_wherever_the_routes_file_put_it() -> None:
    sent = sending()
    router = APIRouter()
    two_factor_routes(router)
    app = FastAPI()
    app.include_router(router, prefix="/account")
    bag: dict[str, object] = {}
    _parked_on(bag, ("email",))
    connection = Request(
        {"type": "http", "method": "GET", "path": "/2fa", "state": bag, "app": app},
    )

    context = await EmailResendForm()._resolve(
        connection,
        a_request("/2fa"),
        OneServiceLocator(await _resender(sent)).as_locator(),
    )

    assert context.path == "/account/2fa/email/resend"


async def test_the_marker_offers_nothing_while_no_code_is_sent_by_email() -> None:
    bag: dict[str, object] = {}
    _parked_on(bag, ("email",))
    connection = Request({"type": "http", "method": "GET", "path": "/2fa", "state": bag})

    context = await EmailResendForm()._resolve(
        connection,
        a_request("/2fa"),
        an_empty_locator(EmailCodeResender),
    )

    assert context.path is None


async def test_the_marker_refuses_a_connection_with_no_state() -> None:
    connection = Request({"type": "http", "method": "GET", "path": "/2fa"})

    with pytest.raises(AccessDeniedError):
        _ = await EmailResendForm()._resolve(
            connection,
            a_request("/2fa"),
            an_empty_locator(EmailCodeResender),
        )
