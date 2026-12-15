from __future__ import annotations

from typing import Final

import pytest
from xtr_http_client_contracts import MultipartFile

from tests.support.behavior_builder import BILLING
from tests.support.builder_contract import BuilderContract
from tests.support.recording_client import RecordingClient
from xtr_gotenberg.builder.pdf.split_pdf_builder import SplitPdfBuilder
from xtr_gotenberg.exception import InvalidBuilderConfigurationError, MissingRequiredFieldError
from xtr_gotenberg.value_object import DownloadFrom
from xtr_gotenberg.version import CheckedVersionFetcher, StaticVersionFetcher, version_policy
from xtr_gotenberg.webhook import WebhookConfigurationRegistry

_DOC = MultipartFile(b"%PDF-doc", "doc.pdf")


def _builder(client: RecordingClient | None = None) -> SplitPdfBuilder:
    return SplitPdfBuilder(
        RecordingClient() if client is None else client,
        CheckedVersionFetcher(StaticVersionFetcher(version_policy.PINNED)),
        WebhookConfigurationRegistry({"billing": BILLING}),
    )


CONTRACT: Final = BuilderContract(
    "/forms/pdf/split",
    _builder,
    node_arguments={
        "download_from": (DownloadFrom("https://example.com/a.pdf"),),
        "webhook_configuration": ("billing",),
    },
    # The route needs every or ranges too, one of two the field table cannot mark required:
    # the request is only complete with one of them.
    required_field_setters={"files": lambda builder: builder.files(_DOC).every(1)},
)


@pytest.mark.anyio
async def test_it_meets_its_route() -> None:
    await CONTRACT.assert_all()


def test_ranges_are_sent_as_one_json_array() -> None:
    builder = _builder().files(_DOC).ranges("1-3", "4", "5,7")

    assert builder.build_payload().body["ranges"] == '["1-3","4","5,7"]'


def test_no_range_at_all_leaves_the_field_out() -> None:
    builder = _builder().ranges("1").ranges()

    assert builder.build_payload().body == {}


def test_every_is_sent_as_an_integer() -> None:
    assert _builder().every(2).build_payload().body == {"every": "2"}


def test_every_and_dropping_signatures_are_configuration_nodes() -> None:
    assert {"every", "drop_signatures"} <= set(SplitPdfBuilder.configuration_nodes())


def test_a_split_with_neither_every_nor_ranges_is_refused() -> None:
    builder = _builder().files(_DOC).drop_signatures()

    with pytest.raises(MissingRequiredFieldError, match="every or ranges"):
        builder._validate()


def test_a_chunk_of_no_page_is_refused() -> None:
    builder = _builder().files(_DOC).every(0)

    with pytest.raises(InvalidBuilderConfigurationError, match="every must be 1 or more"):
        builder._validate()


def test_both_every_and_ranges_are_left_for_gotenberg_to_refuse() -> None:
    builder = _builder().files(_DOC).every(2).ranges("1")

    builder._validate()

    assert builder.build_payload().body == {"files": (_DOC,), "every": "2", "ranges": '["1"]'}


@pytest.mark.anyio
async def test_generate_sends_nothing_without_a_way_to_split() -> None:
    client = RecordingClient()

    with pytest.raises(MissingRequiredFieldError):
        _ = await _builder(client).files(_DOC).generate()

    assert client.calls == []


@pytest.mark.anyio
async def test_generate_sends_the_ranges_to_the_split_route() -> None:
    client = RecordingClient()

    _ = await _builder(client).files(_DOC).ranges("1", "2-3").generate()

    [(endpoint, payload)] = client.calls
    assert (endpoint, payload.body) == (
        "forms/pdf/split",
        {"files": (_DOC,), "ranges": '["1","2-3"]'},
    )
