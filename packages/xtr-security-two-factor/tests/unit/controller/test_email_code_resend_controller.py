"""The endpoint a pending sign-in asks for its emailed code again at."""

from __future__ import annotations

import json
from collections.abc import MutableMapping
from typing import TYPE_CHECKING, cast, final

import pytest
from xtr_http_kernel.bridge import Response, ResponseFactory
from xtr_security_core.exception import AccessDeniedError
from xtr_security_csrf import CsrfTokenManager, CsrfTokenManagerInterface, SessionTokenStorage
from xtr_security_http.security_request_attributes import SecurityRequestAttributes

from tests.support.emails import Sending, sending
from tests.support.models import EARLIER, NOW, an_email_credential
from tests.support.sign_in import a_first_factor_token
from tests.support.submissions import FORM, JSON, a_submission, in_a_session
from tests.support.translators import DomainNamingTranslator
from tests.support.wiring import OneServiceLocator, an_empty_locator
from xtr_security_two_factor._parked_sign_in import ParkedSignIn, park_sign_in
from xtr_security_two_factor.authentication.token.two_factor_token import TwoFactorToken
from xtr_security_two_factor.controller.email_code_resend_controller import (
    EmailCodeResendController,
)
from xtr_security_two_factor.decorator.two_factor_form_context import TwoFactorFormContext
from xtr_security_two_factor.email._send_notices import (
    SendNotice,
    note_send_failed,
    read_send_notice,
)
from xtr_security_two_factor.email.email_code_resender import EmailCodeResender
from xtr_security_two_factor.repository.in_memory.email_credential_repository import (
    EmailCredentialRepository,
)

if TYPE_CHECKING:
    from collections.abc import Mapping, Sequence

    from xtr_http_foundation import Session
    from xtr_http_message_contracts import ServerRequestInterface
    from xtr_translation_contracts import TranslatorInterface

pytestmark = pytest.mark.anyio

_TOKEN_ID = "two_factor"


@final
class _Served:
    """A request of a pending sign-in, its session, and the token manager over it."""

    def __init__(
        self,
        *,
        providers: Sequence[str] = ("email", "totp"),
        media_type: str = FORM,
        fields: Mapping[str, object] | None = None,
        csrf_token_id: str | None = _TOKEN_ID,
        parked: bool = True,
    ) -> None:
        request, self.session = in_a_session(
            a_submission("/2fa/email/resend", fields=fields or {}, media_type=media_type),
        )
        bag = request.get_attribute(SecurityRequestAttributes.STATE_BAG)
        assert isinstance(bag, MutableMapping)
        if parked:
            park_sign_in(
                cast("MutableMapping[str, object]", bag),
                ParkedSignIn(
                    TwoFactorToken(a_first_factor_token(), "main", list(providers), 1_700_000_000),
                    _form(csrf_token_id),
                    realm="default",
                    auth_form_path="/2fa",
                ),
            )
        self.request: ServerRequestInterface = request
        self.manager = CsrfTokenManager(SessionTokenStorage(self.session))

    async def with_token(self) -> ServerRequestInterface:
        """Return the request carrying a forgery token the manager minted for the code form."""
        token = (await self.manager.get_token(_TOKEN_ID)).get_value()
        return self.request.with_parsed_body({"_csrf_token": token})


def _form(csrf_token_id: str | None) -> TwoFactorFormContext:
    return TwoFactorFormContext(
        firewall_name="main",
        provider_name="email",
        other_provider_names=("totp",),
        auth_code_parameter_name="_auth_code",
        trusted_parameter_name="_trusted",
        csrf_parameter_name="_csrf_token",
        csrf_token_id=csrf_token_id,
        check_path="/2fa_check",
        logout_path="/logout",
    )


async def _addresses() -> EmailCredentialRepository:
    credentials = EmailCredentialRepository()
    await credentials.save(an_email_credential(confirmed_at=EARLIER))
    return credentials


async def _controller(
    sent: Sending,
    manager: CsrfTokenManagerInterface | None,
    *,
    enabled: bool = True,
    translator: TranslatorInterface | None = None,
) -> EmailCodeResendController:
    resender = EmailCodeResender(await _addresses(), sent.generator())
    return EmailCodeResendController(
        OneServiceLocator(resender).as_locator(),
        an_empty_locator(CsrfTokenManagerInterface)
        if manager is None
        else OneServiceLocator[CsrfTokenManagerInterface](manager).as_locator(),
        enabled=enabled,
        translator=translator,
    )


def _response() -> Response:
    return ResponseFactory().create_response()


async def _document(response: Response) -> object:
    return cast("object", json.loads(await response.get_body().get_contents()))


async def _notice(session: Session) -> SendNotice:
    return await read_send_notice(session)


async def test_a_form_asking_again_is_sent_a_code_and_sent_back_to_the_form() -> None:
    sent, served = sending(), _Served()
    controller = await _controller(sent, served.manager)

    answered = await controller.index_action(await served.with_token(), _response())

    assert answered.get_status_code() == 303
    assert answered.get_header_line("Location") == "/2fa"
    assert [mail.purpose for mail in sent.mailer.sent] == ["sign_in"]
    assert await _notice(served.session) == SendNotice(resent=True)


async def test_a_form_asking_again_too_soon_keeps_nothing_the_sender_tells_the_wait() -> None:
    sent, served = sending(), _Served()
    controller = await _controller(sent, served.manager)
    _ = await controller.index_action(await served.with_token(), _response())
    _ = await _notice(served.session)
    sent.clock.sleep(10)

    answered = await controller.index_action(await served.with_token(), _response())

    assert answered.get_status_code() == 303
    assert len(sent.mailer.sent) == 1
    assert await _notice(served.session) == SendNotice()


async def test_a_form_asking_again_too_soon_after_a_failure_still_tells_the_failure() -> None:
    sent, served = sending(), _Served()
    sent.mailer.refusing = True
    controller = await _controller(sent, served.manager)
    _ = await controller.index_action(await served.with_token(), _response())
    sent.mailer.refusing = False
    sent.clock.sleep(10)

    _ = await controller.index_action(await served.with_token(), _response())

    assert await _notice(served.session) == SendNotice(send_failed=True)


async def test_a_form_whose_code_the_mailer_could_not_send_is_told_so_on_the_form() -> None:
    sent, served = sending(), _Served()
    sent.mailer.refusing = True
    controller = await _controller(sent, served.manager)

    answered = await controller.index_action(await served.with_token(), _response())

    assert answered.get_status_code() == 303
    assert await _notice(served.session) == SendNotice(send_failed=True)


async def test_a_client_speaking_json_is_answered_accepted() -> None:
    sent, served = sending(), _Served(media_type=JSON)
    controller = await _controller(sent, None)

    answered = await controller.index_action(served.request, _response())

    assert answered.get_status_code() == 202
    assert await _document(answered) == {"status": "sent"}
    assert answered.get_header_line("Cache-Control") == "no-store"


async def test_a_client_speaking_json_sent_a_code_ends_the_failure_the_form_was_telling() -> None:
    sent, served = sending(), _Served(media_type=JSON)
    await note_send_failed(served.session)
    controller = await _controller(sent, None)

    answered = await controller.index_action(served.request, _response())

    assert answered.get_status_code() == 202
    assert await _notice(served.session) == SendNotice()


async def test_a_client_speaking_json_whose_code_was_held_back_leaves_the_failure_told() -> None:
    sent, served = sending(), _Served(media_type=JSON)
    controller = await _controller(sent, None)
    _ = await controller.index_action(served.request, _response())
    await note_send_failed(served.session)
    sent.clock.sleep(15)

    answered = await controller.index_action(served.request, _response())

    assert answered.get_status_code() == 429
    assert await _notice(served.session) == SendNotice(send_failed=True)


async def test_a_client_speaking_json_too_soon_is_told_when_to_ask_again() -> None:
    sent, served = sending(), _Served(media_type=JSON)
    controller = await _controller(sent, None)
    _ = await controller.index_action(served.request, _response())
    sent.clock.sleep(15)

    answered = await controller.index_action(served.request, _response())

    assert answered.get_status_code() == 429
    assert answered.get_header_line("Retry-After") == "45"
    assert await _document(answered) == {
        "error": "too_soon",
        "message": "Wait a moment before asking for another code.",
        "retry_after": 45,
    }


async def test_a_client_speaking_json_is_told_the_code_could_not_be_sent() -> None:
    sent, served = sending(), _Served(media_type=JSON)
    sent.mailer.refusing = True
    controller = await _controller(sent, None)

    answered = await controller.index_action(served.request, _response())

    assert answered.get_status_code() == 503
    assert cast("dict[str, object]", await _document(answered))["error"] == "send_failed"


async def test_a_client_speaking_json_whose_code_could_not_be_sent_tells_the_form_too() -> None:
    sent, served = sending(), _Served(media_type=JSON)
    sent.mailer.refusing = True
    controller = await _controller(sent, None)

    answered = await controller.index_action(served.request, _response())

    assert answered.get_status_code() == 503
    assert await _notice(served.session) == SendNotice(send_failed=True)


async def test_a_client_speaking_json_with_no_confirmed_address_is_told_so() -> None:
    sent, served = sending(), _Served(media_type=JSON)
    controller = EmailCodeResendController(
        OneServiceLocator(
            EmailCodeResender(EmailCredentialRepository(), sent.generator()),
        ).as_locator(),
        an_empty_locator(CsrfTokenManagerInterface),
        enabled=True,
    )

    answered = await controller.index_action(served.request, _response())

    assert answered.get_status_code() == 409
    assert cast("dict[str, object]", await _document(answered))["error"] == "no_address"


async def test_a_refusals_message_is_translated() -> None:
    sent, served = sending(), _Served(media_type=JSON)
    sent.mailer.refusing = True
    controller = await _controller(sent, None, translator=DomainNamingTranslator())

    answered = await controller.index_action(served.request, _response())

    message = cast("dict[str, object]", await _document(answered))["message"]
    assert isinstance(message, str)
    assert message.startswith("two_factor: ")


async def test_a_form_carrying_no_token_is_refused_and_nothing_is_sent() -> None:
    sent, served = sending(), _Served()
    controller = await _controller(sent, served.manager)

    answered = await controller.index_action(served.request, _response())

    assert answered.get_status_code() == 403
    assert sent.mailer.sent == []


async def test_a_body_merely_mentioning_json_is_refused_without_a_token() -> None:
    sent = sending()
    served = _Served(media_type="text/plain; charset=json", fields={"code": "1"})
    controller = await _controller(sent, served.manager)

    answered = await controller.index_action(served.request, _response())

    assert answered.get_status_code() == 403
    assert sent.mailer.sent == []


async def test_a_refused_client_asking_for_json_is_told_why() -> None:
    sent, served = sending(), _Served()
    controller = await _controller(sent, served.manager)

    answered = await controller.index_action(
        served.request.with_header("Accept", "application/json"),
        _response(),
    )

    assert answered.get_status_code() == 403
    assert cast("dict[str, object]", await _document(answered))["error"] == "invalid_csrf_token"


async def test_a_code_form_carrying_no_token_lets_json_alone_ask_again() -> None:
    sent, served = sending(), _Served(csrf_token_id=None)
    controller = await _controller(sent, served.manager)

    answered = await controller.index_action(await served.with_token(), _response())

    assert answered.get_status_code() == 403
    assert sent.mailer.sent == []


async def test_a_request_carrying_no_pending_sign_in_is_denied() -> None:
    sent, served = sending(), _Served(parked=False)
    controller = await _controller(sent, served.manager)

    with pytest.raises(AccessDeniedError):
        _ = await controller.index_action(await served.with_token(), _response())


async def test_a_pending_sign_in_owing_no_emailed_code_is_denied() -> None:
    sent, served = sending(), _Served(providers=("totp",))
    controller = await _controller(sent, served.manager)

    with pytest.raises(AccessDeniedError):
        _ = await controller.index_action(await served.with_token(), _response())


async def test_a_pending_sign_in_asked_for_another_providers_code_now_is_denied() -> None:
    sent, served = sending(), _Served(providers=("totp", "email"))
    controller = await _controller(sent, served.manager)

    with pytest.raises(AccessDeniedError):
        _ = await controller.index_action(await served.with_token(), _response())
    assert sent.mailer.sent == []


async def test_a_request_with_no_state_is_denied() -> None:
    sent = sending()
    controller = await _controller(sent, None)

    with pytest.raises(AccessDeniedError):
        _ = await controller.index_action(a_submission(media_type=JSON), _response())


async def test_the_user_and_realm_are_the_pending_sign_ins_whatever_the_body_says() -> None:
    sent = sending()
    served = _Served(media_type=JSON, fields={"user": "eve", "realm": "admin"})
    controller = await _controller(sent, None)

    _ = await controller.index_action(served.request, _response())

    assert [(mail.user_identifier, mail.realm) for mail in sent.mailer.sent] == [
        ("ada", "default"),
    ]


async def test_with_email_off_the_route_is_not_found() -> None:
    sent, served = sending(), _Served(media_type=JSON)
    controller = await _controller(sent, None, enabled=False)

    answered = await controller.index_action(served.request, _response())

    assert answered.get_status_code() == 404
    assert sent.mailer.sent == []


async def test_a_code_sent_again_spends_the_one_sent_before() -> None:
    sent, served = sending(), _Served(media_type=JSON)
    controller = await _controller(sent, None)
    _ = await controller.index_action(served.request, _response())
    first = await sent.codes.find_active("default", "ada", "sign_in", NOW)
    sent.clock.sleep(60)

    _ = await controller.index_action(served.request, _response())

    assert first is not None
    assert first.is_used() is True


async def test_its_reading_names_whether_codes_are_sent_by_email() -> None:
    controller = await _controller(sending(), None, enabled=False)

    assert repr(controller) == "EmailCodeResendController(enabled=False)"


async def test_a_form_of_a_user_with_no_confirmed_address_is_sent_back_told_nothing() -> None:
    sent, served = sending(), _Served()
    controller = EmailCodeResendController(
        OneServiceLocator(
            EmailCodeResender(EmailCredentialRepository(), sent.generator()),
        ).as_locator(),
        OneServiceLocator[CsrfTokenManagerInterface](served.manager).as_locator(),
        enabled=True,
    )

    answered = await controller.index_action(await served.with_token(), _response())

    assert answered.get_status_code() == 303
    assert await _notice(served.session) == SendNotice()


async def test_a_form_whose_request_keeps_no_session_is_sent_back_all_the_same() -> None:
    sent, served = sending(), _Served()
    controller = await _controller(sent, served.manager)
    request = await served.with_token()
    bag = request.get_attribute(SecurityRequestAttributes.STATE_BAG)
    assert isinstance(bag, MutableMapping)
    unkept = dict(cast("MutableMapping[str, object]", bag))
    del unkept[SecurityRequestAttributes.SECURITY_STATE]

    answered = await controller.index_action(
        request.with_attribute(SecurityRequestAttributes.STATE_BAG, unkept),
        _response(),
    )

    assert answered.get_status_code() == 303
    assert len(sent.mailer.sent) == 1
