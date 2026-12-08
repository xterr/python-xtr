"""Answering a request of the step's routes: JSON to a client speaking it, a redirect to a form."""

from __future__ import annotations

import json
from typing import cast

import pytest
from xtr_http_kernel.bridge import Response, ResponseFactory

from tests.support.submissions import FORM, JSON, a_submission
from tests.support.translators import DomainNamingTranslator
from xtr_security_two_factor.controller._answers import (
    error_answer,
    json_answer,
    media_type_of,
    not_found,
    see_other,
    wants_json,
)

pytestmark = pytest.mark.anyio


def _response() -> Response:
    return ResponseFactory().create_response()


async def _document(response: Response) -> object:
    return cast("object", json.loads(await response.get_body().get_contents()))


def test_the_media_type_is_read_without_its_parameters_and_in_lower_case() -> None:
    request = a_submission(media_type="Application/JSON; charset=utf-8")

    assert media_type_of(request) == "application/json"


@pytest.mark.parametrize("media_type", [JSON, "application/problem+json"])
def test_a_json_body_is_answered_in_json(media_type: str) -> None:
    assert wants_json(a_submission(media_type=media_type))


@pytest.mark.parametrize(
    "accept",
    ["application/json", "text/html;q=0.5, application/json", "application/vnd.api+json"],
)
def test_a_form_whose_accept_prefers_json_is_answered_in_json(accept: str) -> None:
    assert wants_json(a_submission(media_type=FORM, headers={"Accept": accept}))


@pytest.mark.parametrize(
    "accept",
    ["", "text/html", "text/html, application/json", "application/json;q=0.1, */*", "a;q=x"],
)
def test_a_form_preferring_anything_else_is_answered_with_a_redirect(accept: str) -> None:
    assert not wants_json(a_submission(media_type=FORM, headers={"Accept": accept}))


async def test_a_json_answer_carries_its_status_and_document() -> None:
    answered = await json_answer(_response(), 202, {"status": "sent"})

    assert answered.get_status_code() == 202
    assert answered.get_header_line("Content-Type") == "application/json"
    assert await _document(answered) == {"status": "sent"}


async def test_no_cache_keeps_a_json_answer() -> None:
    answered = await json_answer(_response(), 200, {})

    assert answered.get_header_line("Cache-Control") == "no-store"
    assert answered.get_header_line("Pragma") == "no-cache"


async def test_an_error_carries_its_code_and_its_message_as_written() -> None:
    answered = await error_answer(_response(), 409, "conflict", "Something clashed.", None)

    assert answered.get_status_code() == 409
    assert await _document(answered) == {"error": "conflict", "message": "Something clashed."}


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
