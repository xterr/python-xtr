from __future__ import annotations

from contextlib import aclosing
from typing import TYPE_CHECKING, Final

import pytest
from xtr_http_client_contracts import InvalidArgumentError, MultipartFile

from xtr_gotenberg.builder import Payload
from xtr_gotenberg.builder.pdf.merge_pdf_builder import MergePdfBuilder
from xtr_gotenberg.client import GotenbergClientInterface
from xtr_gotenberg.result import GotenbergAsyncResult
from xtr_gotenberg.testing import GotenbergClientAsserter, RecordedCall, RecordedPart
from xtr_gotenberg.version import (
    CheckedVersionFetcher,
    HttpVersionFetcher,
    StaticVersionFetcher,
    version_policy,
)
from xtr_gotenberg.webhook import WebhookConfigurationRegistry

if TYPE_CHECKING:
    from collections.abc import Callable
    from pathlib import Path

    from xtr_gotenberg.result import GotenbergFileResult

pytestmark = pytest.mark.anyio

_MERGE: Final = "forms/pdf/merge"
_A: Final = MultipartFile(b"%PDF-a", "a.pdf", "application/pdf")
_B: Final = MultipartFile(b"%PDF-b", "b.pdf", "application/pdf")


def _merge(client: GotenbergClientInterface) -> MergePdfBuilder:
    return MergePdfBuilder(
        client,
        CheckedVersionFetcher(StaticVersionFetcher(version_policy.PINNED)),
        WebhookConfigurationRegistry({}),
    )


async def _read(result: GotenbergFileResult) -> bytes:
    async with aclosing(result.chunks()) as chunks:
        return b"".join([chunk async for chunk in chunks])


async def _called(*calls: tuple[str, Payload]) -> GotenbergClientAsserter:
    asserter = GotenbergClientAsserter()
    for endpoint, payload in calls:
        async with await asserter.call(endpoint, payload):
            pass
    return asserter


def test_it_is_a_gotenberg_client() -> None:
    assert isinstance(GotenbergClientAsserter(), GotenbergClientInterface)


def test_nothing_is_recorded_before_a_call() -> None:
    assert GotenbergClientAsserter().get_calls() == ()


async def test_it_records_each_call_in_order() -> None:
    asserter = await _called(
        (_MERGE, Payload({"files": (_A,)}, {"Gotenberg-Trace": "job-1"})),
        ("forms/pdf/split", Payload({"splitMode": "pages"}, {})),
    )

    assert asserter.get_calls() == (
        RecordedCall(
            _MERGE,
            {"Gotenberg-Trace": "job-1"},
            (RecordedPart("files", "a.pdf", "application/pdf", b"%PDF-a"),),
        ),
        RecordedCall("forms/pdf/split", {}, (RecordedPart("splitMode", None, None, "pages"),)),
    )


async def test_a_builder_sent_through_it_is_recorded_as_it_was_built() -> None:
    asserter = GotenbergClientAsserter()

    _ = await _merge(asserter).files(_A, _B).drop_signatures().generate()

    assert asserter.get_calls()[0].parts == (
        RecordedPart("files", "a.pdf", "application/pdf", b"%PDF-a"),
        RecordedPart("files", "b.pdf", "application/pdf", b"%PDF-b"),
        RecordedPart("dropSignatures", None, None, "true"),
    )


async def test_a_builder_gets_back_the_file_it_is_configured_to_answer_with() -> None:
    asserter = GotenbergClientAsserter(b"%PDF-merged", "merged.pdf", "application/pdf")

    result = await _merge(asserter).files(_A).generate()

    assert (result.get_file_name(), await _read(result)) == ("merged.pdf", b"%PDF-merged")


async def test_a_path_answers_with_the_bytes_of_its_file(tmp_path: Path) -> None:
    answer = tmp_path / "merged.pdf"
    _ = answer.write_bytes(b"%PDF-on-disk")

    result = await _merge(GotenbergClientAsserter(answer)).files(_A).generate()

    assert await _read(result) == b"%PDF-on-disk"


async def test_it_answers_a_pdf_named_document_by_default() -> None:
    result = await _merge(GotenbergClientAsserter()).files(_A).generate()

    assert (result.get_file_name(), result.get_content_type()) == (
        "document.pdf",
        "application/pdf",
    )


async def test_every_call_is_answered_with_the_whole_file() -> None:
    asserter = GotenbergClientAsserter(b"%PDF-merged")
    first = await _merge(asserter).files(_A).generate()
    second = await _merge(asserter).files(_A).generate()

    _ = await _read(first)

    assert await _read(second) == b"%PDF-merged"


async def test_a_request_naming_a_webhook_is_acknowledged_as_gotenberg_does() -> None:
    builder = _merge(GotenbergClientAsserter()).files(_A)

    result = await builder.webhook_url(
        "https://a.test/file", "https://a.test/events"
    ).generate_async()

    assert isinstance(result, GotenbergAsyncResult)


async def test_a_path_naming_no_file_is_refused_and_not_recorded(tmp_path: Path) -> None:
    asserter = GotenbergClientAsserter()
    payload = Payload({"files": (MultipartFile(tmp_path / "missing.pdf", "missing.pdf"),)}, {})

    with pytest.raises(InvalidArgumentError):
        _ = await asserter.call(_MERGE, payload)

    assert asserter.get_calls() == ()


async def test_it_reports_a_server_that_is_up() -> None:
    assert (await GotenbergClientAsserter().health()).up


async def test_it_runs_the_pinned_release() -> None:
    assert await GotenbergClientAsserter().version() == version_policy.PINNED


async def test_a_builder_asking_it_for_the_version_may_send() -> None:
    asserter = GotenbergClientAsserter()
    builder = MergePdfBuilder(
        asserter,
        CheckedVersionFetcher(HttpVersionFetcher(asserter)),
        WebhookConfigurationRegistry({}),
    )

    _ = await builder.files(_A).generate()

    asserter.assert_endpoint_called(_MERGE)


async def test_an_endpoint_called_passes() -> None:
    asserter = await _called(("forms/pdf/split", Payload({}, {})), (_MERGE, Payload({}, {})))

    asserter.assert_endpoint_called("forms/pdf/split")


async def test_an_endpoint_never_called_fails_with_the_endpoint_added_to_those_called() -> None:
    asserter = await _called((_MERGE, Payload({}, {})))

    with pytest.raises(AssertionError) as failure:
        asserter.assert_endpoint_called("forms/pdf/split")

    lines = str(failure.value).splitlines()
    assert lines[-2:] == [f" {_MERGE}", "+forms/pdf/split"]


async def test_a_form_field_of_the_last_call_holding_the_value_passes() -> None:
    asserter = await _called(
        (_MERGE, Payload({"dropSignatures": "true"}, {})),
        (_MERGE, Payload({"dropSignatures": "false"}, {})),
    )

    asserter.assert_form_field_equals("dropSignatures", "false")


async def test_a_form_field_holding_another_value_fails_with_a_diff_of_the_last_call() -> None:
    asserter = await _called((_MERGE, Payload({"dropSignatures": "false"}, {})))

    with pytest.raises(AssertionError) as failure:
        asserter.assert_form_field_equals("dropSignatures", "true")

    lines = str(failure.value).splitlines()
    assert lines[-2:] == ["-dropSignatures = 'false'", "+dropSignatures = 'true'"]


async def test_a_file_part_of_the_last_call_passes() -> None:
    asserter = await _called((_MERGE, Payload({"files": (_A,)}, {})))

    asserter.assert_file_part_present("files", "a.pdf")


async def test_a_file_part_missing_from_the_last_call_fails() -> None:
    asserter = await _called(
        (_MERGE, Payload({"files": (_B,)}, {})),
        (_MERGE, Payload({"files": (_A,)}, {})),
    )

    with pytest.raises(AssertionError):
        asserter.assert_file_part_present("files", "b.pdf")


async def test_a_header_of_the_last_call_holding_the_value_passes() -> None:
    asserter = await _called((_MERGE, Payload({}, {"Gotenberg-Trace": "job-1"})))

    asserter.assert_header_equals("Gotenberg-Trace", "job-1")


async def test_a_header_holding_another_value_fails() -> None:
    asserter = await _called((_MERGE, Payload({}, {"Gotenberg-Trace": "job-1"})))

    with pytest.raises(AssertionError):
        asserter.assert_header_equals("Gotenberg-Trace", "job-2")


def _form_field(asserter: GotenbergClientAsserter) -> None:
    asserter.assert_form_field_equals("dropSignatures", "true")


def _file_part(asserter: GotenbergClientAsserter) -> None:
    asserter.assert_file_part_present("files", "a.pdf")


def _header(asserter: GotenbergClientAsserter) -> None:
    asserter.assert_header_equals("Gotenberg-Trace", "job-1")


@pytest.mark.parametrize("check", [_form_field, _file_part, _header])
def test_a_check_of_a_call_fails_when_gotenberg_was_never_called(
    check: Callable[[GotenbergClientAsserter], None],
) -> None:
    with pytest.raises(AssertionError, match="never called"):
        check(GotenbergClientAsserter())
