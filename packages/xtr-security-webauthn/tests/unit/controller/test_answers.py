"""Answering a request of the passkey routes, and reading what it posted."""

from __future__ import annotations

import json
from typing import cast

import pytest
from xtr_http_kernel.bridge import Response, ResponseFactory
from xtr_http_message import ServerRequest

from xtr_security_webauthn.controller._answers import error_answer, not_found, posted_object
from xtr_security_webauthn.public_key_credential_loader import MAX_CREDENTIAL_SIZE

pytestmark = pytest.mark.anyio


def _response() -> Response:
    return ResponseFactory().create_response()


async def _document(response: Response) -> object:
    return cast("object", json.loads(await response.get_body().get_contents()))


def _posting(body: bytes) -> ServerRequest:
    headers = {"Content-Type": "application/json"}
    return ServerRequest("POST", "https://testserver/account/passkeys/rename", headers, body)


async def test_an_error_carries_its_code_and_its_message() -> None:
    answered = await error_answer(_response(), 409, "conflict", "Something clashed.")

    assert answered.get_status_code() == 409
    assert await _document(answered) == {"error": "conflict", "message": "Something clashed."}


async def test_no_cache_keeps_an_error() -> None:
    answered = await error_answer(_response(), 409, "conflict", "Something clashed.")

    assert answered.get_header_line("Cache-Control") == "no-store"
    assert answered.get_header_line("Pragma") == "no-cache"


async def test_an_error_with_no_wait_carries_no_retry_after() -> None:
    answered = await error_answer(_response(), 409, "conflict", "Something clashed.")

    assert not answered.has_header("Retry-After")


async def test_a_wait_is_told_in_the_document_and_the_header() -> None:
    answered = await error_answer(_response(), 429, "too_soon", "Wait.", retry_after=30)

    assert (await _document(answered), answered.get_header_line("Retry-After")) == (
        {"error": "too_soon", "message": "Wait.", "retry_after": 30},
        "30",
    )


def test_a_route_a_firewall_does_not_run_is_not_found() -> None:
    answered = not_found(_response())

    assert answered.get_status_code() == 404
    assert answered.get_header_line("Cache-Control") == "no-store"


async def test_a_posted_object_is_read() -> None:
    posted = await posted_object(_posting(b'{"id": "AQID", "label": "Laptop"}'))

    assert posted == {"id": "AQID", "label": "Laptop"}


@pytest.mark.parametrize("body", [b"[1, 2]", b'"text"', b"3", b"null"])
async def test_json_that_is_no_object_is_none(body: bytes) -> None:
    assert await posted_object(_posting(body)) is None


@pytest.mark.parametrize("body", [b"", b"not json", b"\xff\xfe"])
async def test_a_body_that_is_no_json_is_none(body: bytes) -> None:
    assert await posted_object(_posting(body)) is None


async def test_a_body_nested_past_the_parsers_stack_is_none_never_an_error() -> None:
    assert await posted_object(_posting(b"[" * 100_000 + b"]" * 100_000)) is None


async def test_a_body_with_room_for_a_credential_and_its_label_is_read() -> None:
    padding = "x" * (MAX_CREDENTIAL_SIZE + 1024 - len('{"p": ""}'))

    posted = await posted_object(_posting(json.dumps({"p": padding}).encode()))

    assert posted == {"p": padding}


async def test_a_body_larger_than_a_credential_and_its_label_is_not_read() -> None:
    padding = "x" * (MAX_CREDENTIAL_SIZE + 1024 - len('{"p": ""}') + 1)

    assert await posted_object(_posting(json.dumps({"p": padding}).encode())) is None
