"""Answering a request of the second step with a JSON document, kept out of every cache."""

from __future__ import annotations

import pytest
from xtr_http_message.factory import HttpFactory

from xtr_security_two_factor.authentication._json_response import (
    json_response,
    uncached,
    written_as_json,
)

pytestmark = pytest.mark.anyio


async def test_it_answers_with_the_status_given() -> None:
    response = await json_response(HttpFactory(), 401, {})

    assert response.get_status_code() == 401


async def test_it_writes_the_document_compactly() -> None:
    response = await json_response(HttpFactory(), 200, {"a": [1, 2], "b": True})

    assert await response.get_body().get_contents() == b'{"a":[1,2],"b":true}'


async def test_it_names_its_body_json() -> None:
    response = await json_response(HttpFactory(), 200, {})

    assert response.get_header_line("Content-Type") == "application/json"


async def test_no_cache_keeps_it() -> None:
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
