"""Answering a request of the step's routes: an error in the step's words, a redirect to a form."""

from __future__ import annotations

import json
from typing import cast

import pytest
from xtr_http_kernel.bridge import Response, ResponseFactory

from tests.support.translators import DomainNamingTranslator
from xtr_security_two_factor.controller._answers import error_answer, not_found, see_other

pytestmark = pytest.mark.anyio


def _response() -> Response:
    return ResponseFactory().create_response()


async def _document(response: Response) -> object:
    return cast("object", json.loads(await response.get_body().get_contents()))


async def test_an_error_carries_its_code_and_its_message_as_written() -> None:
    answered = await error_answer(_response(), 409, "conflict", "Something clashed.", None)

    assert answered.get_status_code() == 409
    assert await _document(answered) == {"error": "conflict", "message": "Something clashed."}


async def test_no_cache_keeps_an_error() -> None:
    answered = await error_answer(_response(), 409, "conflict", "Something clashed.", None)

    assert answered.get_header_line("Cache-Control") == "no-store"
    assert answered.get_header_line("Pragma") == "no-cache"


async def test_a_wait_is_told_in_the_document_and_the_header() -> None:
    answered = await error_answer(_response(), 429, "too_soon", "Wait.", None, retry_after=30)

    assert (await _document(answered), answered.get_header_line("Retry-After")) == (
        {"error": "too_soon", "message": "Wait.", "retry_after": 30},
        "30",
    )


async def test_an_errors_message_is_translated_in_the_steps_domain() -> None:
    answered = await error_answer(_response(), 409, "conflict", "Clash.", DomainNamingTranslator())

    assert await _document(answered) == {"error": "conflict", "message": "two_factor: Clash."}


def test_a_form_is_sent_on_with_a_see_other_no_cache_keeps() -> None:
    answered = see_other(_response(), "/2fa")

    assert answered.get_status_code() == 303
    assert answered.get_header_line("Location") == "/2fa"
    assert answered.get_header_line("Cache-Control") == "no-store"


def test_a_route_turned_off_is_not_found() -> None:
    assert not_found(_response()).get_status_code() == 404
