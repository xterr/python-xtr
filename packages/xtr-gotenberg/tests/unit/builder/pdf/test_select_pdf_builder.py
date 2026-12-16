from __future__ import annotations

from typing import Final

import pytest
from xtr_http_client_contracts import MultipartFile

from tests.support.behavior_builder import BILLING
from tests.support.builder_contract import BuilderContract
from tests.support.recording_client import RecordingClient
from xtr_gotenberg.builder.pdf.select_pdf_builder import SelectPdfBuilder
from xtr_gotenberg.exception import MissingRequiredFieldError
from xtr_gotenberg.value_object import DownloadFrom
from xtr_gotenberg.version import CheckedVersionFetcher, StaticVersionFetcher, version_policy
from xtr_gotenberg.webhook import WebhookConfigurationRegistry

_DOC = MultipartFile(b"%PDF-doc", "doc.pdf")


def _builder(client: RecordingClient | None = None) -> SelectPdfBuilder:
    return SelectPdfBuilder(
        RecordingClient() if client is None else client,
        CheckedVersionFetcher(StaticVersionFetcher(version_policy.PINNED)),
        WebhookConfigurationRegistry({"billing": BILLING}),
    )


CONTRACT: Final = BuilderContract(
    "/forms/pdf/select",
    _builder,
    node_arguments={
        "download_from": (DownloadFrom("https://example.com/a.pdf"),),
        "webhook_configuration": ("billing",),
    },
    required_field_setters={
        "files": lambda builder: builder.files(_DOC),
        "pages": lambda builder: builder.pages("3,1-2"),
    },
)


@pytest.mark.anyio
async def test_it_meets_its_route() -> None:
    await CONTRACT.assert_all()


def test_the_pages_to_keep_are_sent_as_given() -> None:
    assert _builder().pages("odd").build_payload().body == {"pages": "odd"}


def test_dropping_signatures_is_a_configuration_node() -> None:
    assert "drop_signatures" in SelectPdfBuilder.configuration_nodes()


def test_blank_pages_are_refused() -> None:
    builder = _builder().files(_DOC).pages("  ")

    with pytest.raises(MissingRequiredFieldError, match="pages"):
        builder._validate()


@pytest.mark.anyio
async def test_generate_sends_the_pages_to_keep_to_the_select_route() -> None:
    client = RecordingClient()

    _ = await _builder(client).files(_DOC).pages("last").drop_signatures().generate()

    [(endpoint, payload)] = client.calls
    assert (endpoint, payload.body) == (
        "forms/pdf/select",
        {"files": (_DOC,), "pages": "last", "dropSignatures": "true"},
    )
