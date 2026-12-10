"""Answering a route with a JSON document, kept out of every cache, and telling who speaks JSON."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING, cast

import pytest
from xtr_http_kernel.bridge import Response, ResponseFactory
from xtr_http_message.factory import HttpFactory

from tests.support.messages import make_message
from xtr_security_http.util.json_answers import (
    UNCACHED,
    json_answer,
    json_response,
    media_type_of,
    uncached,
    wants_json,
    written_as_json,
)

if TYPE_CHECKING:
    from xtr_http_message_contracts import ServerRequestInterface

pytestmark = pytest.mark.anyio

_FORM = "application/x-www-form-urlencoded"
_JSON = "application/json"


def _submission(media_type: str, accept: str | None = None) -> ServerRequestInterface:
    headers = {"Content-Type": media_type}
    if accept is not None:
        headers["Accept"] = accept
    return make_message(method="POST", headers=headers)


def _response() -> Response:
    return ResponseFactory().create_response()


async def _document(response: Response) -> object:
    return cast("object", json.loads(await response.get_body().get_contents()))


def test_the_media_type_is_read_without_its_parameters_and_in_lower_case() -> None:
    assert media_type_of(_submission("Application/JSON; charset=utf-8")) == _JSON


def test_a_request_with_no_body_type_has_an_empty_media_type() -> None:
    assert media_type_of(make_message(method="POST")) == ""


@pytest.mark.parametrize("media_type", [_JSON, "application/problem+json"])
def test_a_json_body_is_answered_in_json(media_type: str) -> None:
    assert wants_json(_submission(media_type))


@pytest.mark.parametrize(
    "accept",
    ["application/json", "text/html;q=0.5, application/json", "application/vnd.api+json"],
)
def test_a_form_whose_accept_prefers_json_is_answered_in_json(accept: str) -> None:
    assert wants_json(_submission(_FORM, accept))


@pytest.mark.parametrize(
    "accept",
    ["", "text/html", "text/html, application/json", "application/json;q=0.1, */*", "a;q=x"],
)
def test_a_form_preferring_anything_else_is_not_answered_in_json(accept: str) -> None:
    assert not wants_json(_submission(_FORM, accept))


async def test_a_json_answer_carries_its_status_and_document() -> None:
    answered = await json_answer(_response(), 202, {"status": "sent"})

    assert answered.get_status_code() == 202
    assert answered.get_header_line("Content-Type") == "application/json"
    assert await _document(answered) == {"status": "sent"}


async def test_no_cache_keeps_a_json_answer() -> None:
    answered = await json_answer(_response(), 200, {})

    assert answered.get_header_line("Cache-Control") == "no-store"
    assert answered.get_header_line("Pragma") == "no-cache"


async def test_a_json_response_answers_with_the_status_given() -> None:
    response = await json_response(HttpFactory(), 401, {})

    assert response.get_status_code() == 401


async def test_a_json_response_writes_the_document_compactly() -> None:
    response = await json_response(HttpFactory(), 200, {"a": [1, 2], "b": True})

    assert await response.get_body().get_contents() == b'{"a":[1,2],"b":true}'


async def test_a_json_response_names_its_body_json() -> None:
    response = await json_response(HttpFactory(), 200, {})

    assert response.get_header_line("Content-Type") == "application/json"


async def test_no_cache_keeps_a_json_response() -> None:
    response = await json_response(HttpFactory(), 200, {})

    assert response.get_header_line("Cache-Control") == "no-store"
    assert response.get_header_line("Pragma") == "no-cache"


def test_an_answer_of_any_kind_is_kept_out_of_every_cache() -> None:
    response = uncached(HttpFactory().create_response(303))

    assert (response.get_header_line("Cache-Control"), response.get_header_line("Pragma")) == (
        "no-store",
        "no-cache",
    )
    assert response.get_status_code() == 303


async def test_a_response_given_is_written_as_json_keeping_its_status() -> None:
    response = await written_as_json(HttpFactory().create_response(202), {"status": "sent"})

    assert response.get_status_code() == 202
    assert await response.get_body().get_contents() == b'{"status":"sent"}'
    assert response.get_header_line("Content-Type") == "application/json"


def test_the_uncached_headers_cannot_be_changed() -> None:
    with pytest.raises(TypeError):
        cast("dict[str, str]", UNCACHED)["cache-control"] = "public"
