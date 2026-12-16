from __future__ import annotations

from typing import assert_type

import pytest
from xtr_http_client_contracts import DecodingError

from tests.support.streamed_response import is_let_go_of, streamed
from xtr_gotenberg.exception import ClientError
from xtr_gotenberg.result import AbstractResult, GotenbergJsonResult

pytestmark = pytest.mark.anyio

_INFO = b'{"a.pdf": {"pages": 3, "encrypted": false}, "b.pdf": {"pages": 1, "encrypted": true}}'
_JSON = {"Content-Type": "application/json"}


def test_it_is_a_result() -> None:
    assert isinstance(GotenbergJsonResult(streamed(_INFO, _JSON)), AbstractResult)


async def test_it_reads_what_gotenberg_found_in_each_file_by_the_name_of_the_file() -> None:
    result = GotenbergJsonResult(streamed(_INFO, _JSON))

    found = await result.json()

    _ = assert_type(found, dict[str, object])
    assert found == {
        "a.pdf": {"pages": 3, "encrypted": False},
        "b.pdf": {"pages": 1, "encrypted": True},
    }


async def test_an_answer_arriving_a_piece_at_a_time_is_read_whole() -> None:
    result = GotenbergJsonResult(streamed([_INFO[:20], _INFO[20:]], _JSON))

    assert sorted(await result.json()) == ["a.pdf", "b.pdf"]


async def test_the_answer_is_let_go_of_once_it_is_read() -> None:
    response = streamed(_INFO, _JSON)

    _ = await GotenbergJsonResult(response).json()

    assert is_let_go_of(response)


async def test_asking_again_gives_what_was_read_the_first_time() -> None:
    result = GotenbergJsonResult(streamed(_INFO, _JSON))
    first = await result.json()

    assert await result.json() == first


async def test_an_answer_with_another_status_is_refused_when_it_is_read() -> None:
    response = streamed(b"", status=204)

    with pytest.raises(ClientError, match="HTTP 204"):
        _ = await GotenbergJsonResult(response).json()

    assert is_let_go_of(response)


@pytest.mark.parametrize("body", [b"%PDF-1.7", b"[1, 2]", b""])
async def test_an_answer_that_is_not_a_json_object_is_refused_and_let_go_of(body: bytes) -> None:
    response = streamed(body, _JSON)

    with pytest.raises(DecodingError):
        _ = await GotenbergJsonResult(response).json()

    assert is_let_go_of(response)
