from __future__ import annotations

from typing import Final, assert_type

import pytest
from xtr_http_client_contracts import MultipartFile

from tests.support.behavior_builder import BILLING
from tests.support.builder_contract import BuilderContract
from tests.support.recording_client import RecordingClient
from tests.support.route_table import table_route
from tests.support.streamed_response import streamed
from xtr_gotenberg.builder.pdf.pipe_pdf_builder import PipePdfBuilder
from xtr_gotenberg.exception import InvalidBuilderConfigurationError, MissingRequiredFieldError
from xtr_gotenberg.result import GotenbergAsyncResult, GotenbergFileResult
from xtr_gotenberg.stage import RenderStage, RotateStage, StampImageStage
from xtr_gotenberg.value_object import DownloadFrom
from xtr_gotenberg.version import CheckedVersionFetcher, StaticVersionFetcher, version_policy
from xtr_gotenberg.webhook import WebhookConfigurationRegistry

_DOC = MultipartFile(b"%PDF-doc", "doc.pdf")
_LOGO = MultipartFile(b"\x89PNG-logo", "logo.png")
_ROTATE: Final = RotateStage(90, pages="1")


def _builder(client: RecordingClient | None = None) -> PipePdfBuilder:
    return PipePdfBuilder(
        RecordingClient() if client is None else client,
        CheckedVersionFetcher(StaticVersionFetcher(version_policy.PINNED)),
        WebhookConfigurationRegistry({"billing": BILLING}),
    )


CONTRACT: Final = BuilderContract(
    "/forms/pdf/pipe",
    _builder,
    node_arguments={
        "download_from": (DownloadFrom("https://example.com/a.pdf"),),
        "webhook_configuration": ("billing",),
    },
    required_field_setters={
        "files": lambda builder: builder.files(_DOC),
        "stages": lambda builder: builder.stages(_ROTATE),
    },
)


@pytest.mark.anyio
async def test_it_meets_its_route() -> None:
    await CONTRACT.assert_all()


def test_with_every_option_set_it_sends_each_field_its_route_reads() -> None:
    builder = (
        _builder()
        .files(_DOC)
        .stages(_ROTATE)
        .archives(MultipartFile(b"PK", "pdfs.zip"))
        .download_from(DownloadFrom("https://example.com/a.pdf"))
    )

    assert set(builder.build_payload().body) == set(table_route("/forms/pdf/pipe").fields)


def test_the_stages_go_as_one_json_array_with_the_files_they_read() -> None:
    builder = _builder().files(_DOC).stages(_ROTATE, StampImageStage(_LOGO))

    assert builder.build_payload().body == {
        "files": (_DOC, _LOGO),
        "stages": (
            '[{"op":"rotate","angle":90,"pages":"1"},{"op":"stamp-image","image":"logo.png"}]'
        ),
    }


@pytest.mark.anyio
async def test_a_pipe_without_stages_is_refused_and_nothing_is_sent() -> None:
    client = RecordingClient()

    with pytest.raises(MissingRequiredFieldError, match=r"stages\(\)"):
        _ = await _builder(client).files(_DOC).generate()

    assert client.calls == []


@pytest.mark.anyio
async def test_a_pipe_without_a_pdf_is_refused_and_nothing_is_sent() -> None:
    client = RecordingClient()

    with pytest.raises(MissingRequiredFieldError, match=r"files\(\)"):
        _ = await _builder(client).stages(_ROTATE).generate()

    assert client.calls == []


def test_it_works_on_pdfs_only() -> None:
    with pytest.raises(InvalidBuilderConfigurationError, match=r"\.pdf"):
        _ = _builder().files(MultipartFile(b"PK", "notes.docx"))


def test_the_stages_are_not_configurable_as_they_belong_to_one_document() -> None:
    assert "stages" not in PipePdfBuilder.configuration_nodes()


@pytest.mark.anyio
async def test_generating_hands_back_the_file_the_last_stage_made() -> None:
    client = RecordingClient()
    client.response = streamed(
        b"\x89PNG-page",
        {"Content-Type": "image/png", "Content-Disposition": 'inline; filename="doc_1.png"'},
    )

    result = await _builder(client).files(_DOC).stages(_ROTATE, RenderStage(pages="1")).generate()

    _ = assert_type(result, GotenbergFileResult)
    assert (client.calls[0][0], result.get_content_type(), result.get_file_name()) == (
        "forms/pdf/pipe",
        "image/png",
        "doc_1.png",
    )


@pytest.mark.anyio
async def test_a_pipe_naming_a_webhook_is_acknowledged_and_delivered_there() -> None:
    client = RecordingClient()
    client.response = streamed(b"", status=204)
    builder = _builder(client).files(_DOC).stages(_ROTATE).webhook_configuration("billing")

    result = await builder.generate_async()

    _ = assert_type(result, GotenbergAsyncResult)
    [(_, payload)] = client.calls
    assert payload.headers["Gotenberg-Webhook-Url"] == BILLING.success_url
