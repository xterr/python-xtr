"""Telling a client speaking JSON that its code failed, and why."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING, cast, final, override

import pytest
from xtr_http_message.factory import HttpFactory
from xtr_security_core.exception import TooManyLoginAttemptsAuthenticationError
from xtr_translation_contracts import TranslatorInterface

from tests.support.submissions import JSON, a_submission
from xtr_security_two_factor.authentication.json_authentication_failure_handler import (
    JsonAuthenticationFailureHandler,
)
from xtr_security_two_factor.exception import InvalidTwoFactorCodeError

if TYPE_CHECKING:
    from collections.abc import Mapping

    from xtr_http_message_contracts import ResponseInterface
    from xtr_security_core.exception import AuthenticationError

pytestmark = pytest.mark.anyio


@final
class _Translator(TranslatorInterface):
    """Translates a message by naming the domain it was looked up in."""

    @override
    def trans(
        self,
        id: str,
        parameters: Mapping[str, object] | None = None,
        domain: str | None = None,
        locale: str | None = None,
    ) -> str:
        del parameters, locale
        return f"{domain}: {id}"

    @override
    def get_locale(self) -> str:
        return "en"


async def _answer(
    error: AuthenticationError,
    translator: TranslatorInterface | None = None,
) -> ResponseInterface:
    return await JsonAuthenticationFailureHandler(
        HttpFactory(),
        translator=translator,
    ).on_authentication_failure(a_submission(media_type=JSON), error)


async def _document(response: ResponseInterface) -> dict[str, object]:
    return cast("dict[str, object]", json.loads(await response.get_body().get_contents()))


async def test_it_answers_that_the_code_failed() -> None:
    response = await _answer(InvalidTwoFactorCodeError())

    assert response.get_status_code() == 401
    assert (await _document(response))["error"] == "two_factor_failed"


async def test_it_carries_the_public_message_never_the_internal_one() -> None:
    response = await _answer(InvalidTwoFactorCodeError("The code 123456 was wrong."))

    assert (await _document(response))["message"] == InvalidTwoFactorCodeError.MESSAGE_KEY


async def test_the_messages_data_is_written_in() -> None:
    response = await _answer(TooManyLoginAttemptsAuthenticationError(3))

    assert "%minutes%" not in str((await _document(response))["message"])


async def test_a_second_step_error_is_translated_in_the_steps_own_domain() -> None:
    response = await _answer(InvalidTwoFactorCodeError(), _Translator())

    assert str((await _document(response))["message"]).startswith("two_factor: ")


async def test_a_security_family_error_is_translated_in_the_familys_domain() -> None:
    response = await _answer(TooManyLoginAttemptsAuthenticationError(3), _Translator())

    assert str((await _document(response))["message"]).startswith("security: ")
