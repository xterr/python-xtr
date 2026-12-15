from __future__ import annotations

import pytest

from tests.support.streamed_response import is_let_go_of, streamed
from xtr_gotenberg.exception import ClientError
from xtr_gotenberg.result import AbstractResult, GotenbergAsyncResult
from xtr_gotenberg.value_object.version import Version


def test_it_is_a_result() -> None:
    assert isinstance(GotenbergAsyncResult(streamed(b"", status=204)), AbstractResult)


def test_a_request_gotenberg_took_on_reports_the_status_it_was_acknowledged_with() -> None:
    assert GotenbergAsyncResult(streamed(b"", status=204)).get_status_code() == 204


def test_it_reads_the_release_gotenberg_says_it_runs() -> None:
    result = GotenbergAsyncResult(streamed(b"", {"Gotenberg-Version": "9.14.0"}, status=204))

    assert result.get_gotenberg_version() == Version.parse("9.14.0")


def test_an_answer_carrying_the_file_itself_is_not_an_acknowledgement() -> None:
    result = GotenbergAsyncResult(streamed(b"%PDF-1.7", status=200))

    with pytest.raises(ClientError, match=r"HTTP 200\b.*HTTP 204\b"):
        _ = result.get_status_code()


@pytest.mark.anyio
async def test_an_acknowledgement_is_let_go_of_once_it_is_checked() -> None:
    response = streamed(b"", status=204)
    result = GotenbergAsyncResult(response)
    still_held = not is_let_go_of(response)

    await result.ensure_accepted()

    assert (still_held, is_let_go_of(response)) == (True, True)


@pytest.mark.anyio
async def test_what_can_be_read_off_an_acknowledgement_still_can_once_it_is_let_go_of() -> None:
    result = GotenbergAsyncResult(streamed(b"", {"Gotenberg-Version": "9.14.0"}, status=204))

    await result.ensure_accepted()

    assert (result.get_status_code(), result.get_gotenberg_version()) == (
        204,
        Version.parse("9.14.0"),
    )


@pytest.mark.anyio
async def test_a_file_sent_where_an_acknowledgement_was_expected_is_refused_and_let_go_of() -> None:
    response = streamed([b"%PDF", b"-1.7"], status=200)

    with pytest.raises(ClientError, match=r"generate\(\)"):
        await GotenbergAsyncResult(response).ensure_accepted()

    assert is_let_go_of(response)
