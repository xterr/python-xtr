from __future__ import annotations

import httpx
import pytest

from xtr_http_client.exception import TransportError
from xtr_http_client.internal.httpx_redirect import exchange, next_hop, same_origin


def _redirecting(asked: list[str], *statuses: int) -> httpx.AsyncClient:
    """A pool answering each status in turn, each towards the next hop, then 200."""

    def answer(request: httpx.Request) -> httpx.Response:
        asked.append(f"{request.method} {request.url.path}")
        if len(asked) > len(statuses):
            return httpx.Response(200)
        return httpx.Response(statuses[len(asked) - 1], headers={"Location": f"/{len(asked)}"})

    return httpx.AsyncClient(transport=httpx.MockTransport(answer))


def _answer(status: int, location: str | None = None) -> httpx.Response:
    headers = {} if location is None else {"Location": location}
    response = httpx.Response(
        status,
        headers=headers,
        request=httpx.Request("GET", "http://example.com/start"),
    )
    if location is not None:
        response.next_request = httpx.Request(
            "GET",
            httpx.URL("http://example.com/start").join(location),
        )

    return response


def test_an_answer_that_is_not_a_redirect_points_nowhere() -> None:
    assert next_hop(_answer(200)) is None


def test_an_absolute_location_is_where_the_next_hop_goes() -> None:
    following = next_hop(_answer(301, "http://elsewhere.test/moved"))

    assert following is not None
    assert str(following.url) == "http://elsewhere.test/moved"


def test_a_relative_location_is_resolved_against_the_url_it_arrived_on() -> None:
    following = next_hop(_answer(302, ".."))

    assert following is not None
    assert str(following.url) == "http://example.com/"


def test_a_location_naming_an_empty_authority_points_nowhere() -> None:
    assert next_hop(_answer(301, "//?foo=bar")) is None


def test_a_next_hop_with_no_host_points_nowhere() -> None:
    response = _answer(301, "http://example.com/moved")
    response.next_request = httpx.Request("GET", httpx.URL("/moved"))

    assert next_hop(response) is None


@pytest.mark.parametrize(
    ("other", "expected"),
    [
        ("http://example.com/elsewhere", True),
        ("http://example.com:80/elsewhere", True),
        ("https://example.com/elsewhere", False),
        ("http://example.org/elsewhere", False),
        ("http://example.com:8057/elsewhere", False),
    ],
)
def test_two_urls_are_one_origin_when_a_connection_would_be_the_same(
    other: str,
    expected: bool,
) -> None:
    one = httpx.URL("http://example.com/start")

    assert same_origin(one, httpx.URL(other)) is expected


@pytest.mark.anyio
@pytest.mark.parametrize("status", [307, 308])
async def test_a_hop_repeating_a_body_that_cannot_be_sent_again_is_refused(status: int) -> None:
    asked: list[str] = []

    async with _redirecting(asked, status) as client:
        outgoing = client.build_request("POST", "http://example.test/start", content=b"x")

        with pytest.raises(TransportError) as refusal:
            _ = await exchange(client, outgoing, None, 5, replays=False)

    assert asked == ["POST /start"]
    assert str(refusal.value) == (
        'Cannot follow the redirect to "http://example.test/1": it repeats a request body '
        "produced as it was sent, which cannot be sent again."
    )


@pytest.mark.anyio
async def test_hops_after_one_that_dropped_the_body_are_followed_whatever_the_body_was() -> None:
    asked: list[str] = []

    async with _redirecting(asked, 303, 307) as client:
        outgoing = client.build_request("POST", "http://example.test/start", content=b"x")

        response, history = await exchange(client, outgoing, None, 5, replays=False)

    assert (response.status_code, len(history)) == (200, 2)
    assert asked == ["POST /start", "GET /1", "GET /2"]


@pytest.mark.anyio
async def test_a_hop_repeating_a_body_that_can_be_sent_again_is_followed() -> None:
    asked: list[str] = []

    async with _redirecting(asked, 307) as client:
        outgoing = client.build_request("POST", "http://example.test/start", content=b"x")

        response, _ = await exchange(client, outgoing, None, 5, replays=True)

    assert response.status_code == 200
    assert asked == ["POST /start", "POST /1"]
