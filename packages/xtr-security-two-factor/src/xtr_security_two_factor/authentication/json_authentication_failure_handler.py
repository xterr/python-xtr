"""Telling a client speaking JSON that its code failed, and why."""

from __future__ import annotations

from typing import TYPE_CHECKING, Final, final, override

from xtr_security_http.authentication.authentication_failure_handler_interface import (
    AuthenticationFailureHandlerInterface,
)
from xtr_security_http.util import json_response
from xtr_translation_contracts import replace_parameters

from xtr_security_two_factor.exception.two_factor_error import TwoFactorError

if TYPE_CHECKING:
    from xtr_http_message_contracts import ResponseInterface, ServerRequestInterface
    from xtr_http_message_contracts.factory import ResponseFactoryInterface
    from xtr_security_core.exception import AuthenticationError
    from xtr_translation_contracts import TranslatorInterface

__all__ = ["JsonAuthenticationFailureHandler"]

#: The translation domain the security family's own failures are translated
#: in: a code check refused by the family — a forged form, an account locked
#: between the two steps, too many attempts — explains itself there.
_SECURITY_DOMAIN: Final = "security"


@final
class JsonAuthenticationFailureHandler(AuthenticationFailureHandlerInterface):
    """Answers a code that failed with ``401`` and the failure's public message.

    The body is ``{"error": "two_factor_failed", "message": ...}``. The message
    is the error's public text, its data written in — translated when a
    translator is given, in the second step's own domain for the step's
    errors and the security family's for the family's. The error's internal
    message is for a log: it may name a user or a reason a client must not
    learn.
    """

    __slots__ = ("_response_factory", "_translator")

    def __init__(
        self,
        response_factory: ResponseFactoryInterface,
        *,
        translator: TranslatorInterface | None = None,
    ) -> None:
        """Record the factory the answer is built with, and the translator of its message.

        Args:
            response_factory: Builds the answer, so the handler names no class.
            translator: Translates the failure's public message, or ``None``
                to show it as it is, its data written in.
        """
        self._response_factory = response_factory
        self._translator = translator

    @override
    async def on_authentication_failure(
        self,
        request: ServerRequestInterface,
        error: AuthenticationError,
    ) -> ResponseInterface:
        """Answer that the code failed, with the failure's public message."""
        del request
        return await json_response(
            self._response_factory,
            401,
            {"error": "two_factor_failed", "message": self._message_of(error)},
        )

    def _message_of(self, error: AuthenticationError) -> str:
        """Return the public text of ``error``, its data written in, translated when possible."""
        key, data = error.get_message_key(), error.get_message_data()
        if self._translator is None:
            return replace_parameters(key, data)
        domain = _SECURITY_DOMAIN
        if isinstance(error, TwoFactorError):
            domain = TwoFactorError.TRANSLATION_DOMAIN
        return self._translator.trans(key, data, domain)
