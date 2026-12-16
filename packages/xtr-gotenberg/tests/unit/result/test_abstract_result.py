from __future__ import annotations

from typing import TYPE_CHECKING, cast, final, override

import pytest
from xtr_http_client import MockResponse

from tests.support.streamed_response import is_let_go_of, streamed
from xtr_gotenberg.exception import ClientError, VersionCompatibilityError
from xtr_gotenberg.result import AbstractResult
from xtr_gotenberg.value_object.version import Version

if TYPE_CHECKING:
    from collections.abc import Callable


@final
class _Document(AbstractResult):
    """What a route answering 200 hands back."""

    @property
    @override
    def _expected_status(self) -> int:
        return 200


@final
class _Accepted(AbstractResult):
    """What a route answering 204 hands back."""

    @property
    @override
    def _expected_status(self) -> int:
        return 204


def test_a_result_that_does_not_say_which_status_it_stands_for_cannot_be_made() -> None:
    make = cast("Callable[..., object]", AbstractResult)

    with pytest.raises(TypeError, match="_expected_status"):
        _ = make(streamed())


def test_it_reports_the_status_gotenberg_answered_with() -> None:
    assert _Document(streamed(status=200)).get_status_code() == 200


def test_nothing_is_checked_when_it_is_made() -> None:
    _ = _Document(streamed(status=204))


@pytest.mark.parametrize("status", [201, 204, 400, 503])
def test_an_answer_with_another_status_is_refused_when_it_is_read(status: int) -> None:
    result = _Document(streamed(status=status))

    with pytest.raises(ClientError, match=rf"HTTP {status}\b.*HTTP 200\b"):
        _ = result.get_status_code()


def test_a_file_asked_of_a_request_naming_a_webhook_says_how_to_send_it() -> None:
    result = _Document(streamed(b"", status=204))

    with pytest.raises(ClientError, match=r"generate_async\(\)"):
        _ = result.get_status_code()


def test_an_acknowledgement_asked_of_a_request_naming_no_webhook_says_how_to_send_it() -> None:
    result = _Accepted(streamed(status=200))

    with pytest.raises(ClientError, match=r"generate\(\)"):
        _ = result.get_status_code()


def test_it_reads_the_release_gotenberg_says_it_runs() -> None:
    result = _Document(streamed(headers={"Gotenberg-Version": "9.14.0"}))

    assert result.get_gotenberg_version() == Version.parse("9.14.0")


def test_an_answer_that_names_no_release_has_none() -> None:
    assert _Document(streamed()).get_gotenberg_version() is None


def test_a_release_that_is_not_one_is_refused() -> None:
    result = _Document(streamed(headers={"Gotenberg-Version": "latest"}))

    with pytest.raises(VersionCompatibilityError):
        _ = result.get_gotenberg_version()


def test_the_release_is_not_read_off_an_answer_with_another_status() -> None:
    result = _Document(streamed(headers={"Gotenberg-Version": "9.14.0"}, status=204))

    with pytest.raises(ClientError):
        _ = result.get_gotenberg_version()


@final
class _CountingCancels(MockResponse):
    """An answer of Gotenberg's that counts how often it was abandoned."""

    cancels = 0

    @override
    async def cancel(self) -> None:
        self.cancels += 1
        await super().cancel()


def _counting(status: int = 200) -> _CountingCancels:
    script = {"http_code": status}
    return _CountingCancels(b"%PDF-1.7", script).issue("POST", "http://g.test/x", {"buffer": False})


@pytest.mark.anyio
async def test_closing_a_result_nobody_read_lets_go_of_its_answer() -> None:
    response = _counting()

    await _Document(response).close()

    assert (response.cancels, is_let_go_of(response)) == (1, True)


@pytest.mark.anyio
async def test_closing_a_result_again_does_nothing_more() -> None:
    response = _counting()
    result = _Document(response)
    await result.close()

    await result.close()

    assert response.cancels == 1


@pytest.mark.anyio
async def test_closing_a_result_whose_answer_was_let_go_of_abandons_nothing() -> None:
    response = _counting()
    async with response:
        pass

    await _Document(response).close()

    assert response.cancels == 0


@pytest.mark.anyio
async def test_a_result_used_as_a_context_hands_itself_back() -> None:
    result = _Document(_counting())

    async with result as entered:
        assert entered is result


@pytest.mark.anyio
async def test_leaving_a_result_s_block_lets_go_of_its_answer() -> None:
    response = _counting()

    async with _Document(response):
        pass

    assert (response.cancels, is_let_go_of(response)) == (1, True)


@pytest.mark.anyio
async def test_leaving_a_result_s_block_on_an_error_lets_go_of_its_answer() -> None:
    response = _counting()

    with pytest.raises(LookupError):
        async with _Document(response):
            raise LookupError

    assert is_let_go_of(response)
