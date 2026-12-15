from __future__ import annotations

import pytest

from xtr_http_client import MockResponse
from xtr_http_client.internal.keeps_body import keeps_body, response_keeps_body

pytestmark = pytest.mark.anyio

_URL = "https://example.com/orders"


@pytest.mark.parametrize(
    ("options", "expected"),
    [
        ({}, True),
        ({"buffer": True}, True),
        ({"buffer": False}, False),
    ],
    ids=["not said", "kept", "not kept"],
)
def test_a_body_is_kept_unless_the_request_says_not_to(
    options: dict[str, object],
    expected: bool,
) -> None:
    assert keeps_body(options) is expected


async def test_a_response_keeps_a_body_nobody_asked_not_to_keep() -> None:
    async with MockResponse(b"kept").issue("GET", _URL, {}) as response:
        assert response_keeps_body(response, {}) is True


async def test_a_response_keeps_no_body_the_request_handed_over_asked_not_to_keep() -> None:
    async with MockResponse(b"kept").issue("GET", _URL, {}) as response:
        assert response_keeps_body(response, {"buffer": False}) is False


async def test_a_response_keeps_no_body_the_client_beneath_asked_not_to_keep() -> None:
    async with MockResponse(b"read once").issue("GET", _URL, {"buffer": False}) as response:
        assert response_keeps_body(response, {}) is False
