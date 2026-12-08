"""The endpoint a pending sign-in asks for its emailed code again at."""

from __future__ import annotations

from collections.abc import MutableMapping
from http import HTTPStatus
from typing import TYPE_CHECKING, Final, cast, final, override

from xtr_security_core.exception import AccessDeniedError
from xtr_security_http.parked_session import parked_session_of
from xtr_security_http.security_request_attributes import SecurityRequestAttributes

from xtr_security_two_factor._parked_sign_in import parked_sign_in
from xtr_security_two_factor.email._send_notices import (
    note_resent,
    note_retry_until,
    note_send_failed,
)
from xtr_security_two_factor.email.email_two_factor_provider import EmailTwoFactorProvider

from ._answers import error_answer, json_answer, not_found, see_other, wants_json
from ._forgery import DEFAULT_CSRF_HEADER, is_unforged

if TYPE_CHECKING:
    from xtr_clock import ClockInterface
    from xtr_dependency_injection import ServiceLocator
    from xtr_http_kernel.bridge import Response
    from xtr_http_message_contracts import ServerRequestInterface
    from xtr_security_csrf import CsrfTokenManagerInterface
    from xtr_translation_contracts import TranslatorInterface

    from xtr_security_two_factor._parked_sign_in import ParkedSignIn
    from xtr_security_two_factor.email.email_code_resender import EmailCodeResender
    from xtr_security_two_factor.email.email_resend_result import EmailResendResult

__all__ = ["EmailCodeResendController"]

_TOO_SOON: Final = "Wait a moment before asking for another code."
"""What a client asking again too soon is told."""

_SEND_FAILED: Final = "The code could not be sent. Try again later, or sign in another way."
"""What a client is told when the mailer could not send the code."""

_NO_ADDRESS: Final = "There is no confirmed email address to send a code to."
"""What a client is told when the user has no confirmed address left."""

_FORGED: Final = "The request could not be verified. Reload the page and try again."
"""What a client posting with neither a valid forgery token nor a JSON body is told."""


@final
class EmailCodeResendController:
    """Sends a pending sign-in's emailed code again, from the code form.

    Answers only a request carrying a pending sign-in that owes a code by
    email — the one the firewall's step parked on the request; any other is
    denied as the firewall denies any request, its user and realm read from
    that sign-in alone, never from what the request carries. The request must
    prove it was not forged: the code form's forgery token, or a JSON body
    (see :mod:`xtr_security_two_factor.controller._forgery`).

    A client speaking JSON is answered ``202`` when a code went out, ``429``
    with ``retry_after`` when it is too soon or a limit was reached, ``503``
    when the mailer could not send it. A form is answered with a ``303`` back
    to the code form, the outcome kept for the page to tell once — through
    :class:`~xtr_security_two_factor.decorator.EmailResendContext`.

    It answers ``404`` when the deployment sends no code by email. The route
    exists either way, because the route loader contributing it is built
    before any configuration is read; the sender of the codes is reached
    through a locator, so this is built whether email is offered or not.
    """

    __slots__ = (
        "_clock",
        "_csrf_header",
        "_csrf_token_managers",
        "_email_code_resenders",
        "_enabled",
        "_translator",
    )

    def __init__(  # noqa: PLR0913 -- the sender, the token manager, the clock, the switch, the header and the translator
        self,
        email_code_resenders: ServiceLocator[EmailCodeResender],
        csrf_token_managers: ServiceLocator[CsrfTokenManagerInterface],
        clock: ClockInterface,
        *,
        enabled: bool,
        csrf_header: str = DEFAULT_CSRF_HEADER,
        translator: TranslatorInterface | None = None,
    ) -> None:
        """Send codes again through the sender a locator holds; answer ``404`` unless ``enabled``.

        Args:
            email_code_resenders: Holds the sender of the codes, registered
                only while codes are sent by email.
            csrf_token_managers: Holds the family's token manager, when one is
                registered.
            clock: The reader of the instant a wait is counted from.
            enabled: Whether the deployment sends codes by email.
            csrf_header: The header a script sends the forgery token in.
            translator: Translates the message of a refusal, or ``None`` to
                send it as written.
        """
        self._email_code_resenders = email_code_resenders
        self._csrf_token_managers = csrf_token_managers
        self._clock = clock
        self._enabled = enabled
        self._csrf_header = csrf_header
        self._translator = translator

    @override
    def __repr__(self) -> str:
        """Name the type and whether codes are sent by email, which is configuration."""
        return f"{type(self).__name__}(enabled={self._enabled!r})"

    async def index_action(
        self,
        request: ServerRequestInterface,
        response: Response,
    ) -> Response:
        """Send the pending sign-in's code again, and answer with what came of it.

        Raises:
            AccessDeniedError: When the request carries no pending sign-in
                owing a code by email.
        """
        if not self._enabled:
            return not_found(response)
        parked = _owing_an_emailed_code(request)
        user = parked.token.get_user()
        if user is None:
            raise AccessDeniedError("The pending sign-in carries no user.")
        as_json = wants_json(request)
        if not await is_unforged(
            request,
            self._csrf_token_managers,
            token_id=parked.form.csrf_token_id,
            parameter=parked.form.csrf_parameter_name,
            header=self._csrf_header,
        ):
            if as_json:
                return await error_answer(
                    response,
                    HTTPStatus.FORBIDDEN,
                    "invalid_csrf_token",
                    _FORGED,
                    self._translator,
                )
            return response.with_status(HTTPStatus.FORBIDDEN)
        resender = await self._email_code_resenders.get(None)
        result = await resender.resend(user, parked.realm)
        if as_json:
            return await self._answered_in_json(response, result)
        await self._noted(request, result)
        return see_other(response, parked.auth_form_path)

    async def _answered_in_json(self, response: Response, result: EmailResendResult) -> Response:
        """Return the JSON answer telling what came of the code sent again."""
        if result.sent:
            return await json_answer(response, HTTPStatus.ACCEPTED, {"status": "sent"})
        if result.send_failed:
            return await error_answer(
                response,
                HTTPStatus.SERVICE_UNAVAILABLE,
                "send_failed",
                _SEND_FAILED,
                self._translator,
            )
        if result.retry_after > 0:
            return await error_answer(
                response,
                HTTPStatus.TOO_MANY_REQUESTS,
                "too_soon",
                _TOO_SOON,
                self._translator,
                retry_after=result.retry_after,
            )
        return await error_answer(
            response,
            HTTPStatus.CONFLICT,
            "no_address",
            _NO_ADDRESS,
            self._translator,
        )

    async def _noted(self, request: ServerRequestInterface, result: EmailResendResult) -> None:
        """Keep what came of the code sent again in the session, for the code form to tell once."""
        session = parked_session_of(request)
        if session is None:
            return
        if result.sent:
            await note_resent(session)
        elif result.send_failed:
            await note_send_failed(session)
        elif result.retry_after > 0:
            await note_retry_until(
                session,
                int(self._clock.now().timestamp()) + result.retry_after,
            )


def _owing_an_emailed_code(request: ServerRequestInterface) -> ParkedSignIn:
    """Return the pending sign-in ``request`` carries, when it owes a code sent by email.

    Raises:
        AccessDeniedError: When it carries none, or one owing no such code.
    """
    bag = request.get_attribute(SecurityRequestAttributes.STATE_BAG)
    parked = (
        parked_sign_in(cast("MutableMapping[str, object]", bag))
        if isinstance(bag, MutableMapping)
        else None
    )
    owed = () if parked is None else parked.token.get_two_factor_providers()
    if parked is None or EmailTwoFactorProvider.ALIAS not in owed:
        raise AccessDeniedError("The request carries no pending sign-in owing an emailed code.")
    return parked
