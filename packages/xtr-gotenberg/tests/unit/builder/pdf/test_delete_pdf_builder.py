from __future__ import annotations

from typing import Final

import pytest
from xtr_http_client_contracts import MultipartFile

from tests.support.behavior_builder import BILLING
from tests.support.builder_contract import BuilderContract
from tests.support.recording_client import RecordingClient
from xtr_gotenberg.builder.pdf.delete_pdf_builder import DeletePdfBuilder
from xtr_gotenberg.exception import MissingRequiredFieldError
from xtr_gotenberg.value_object import DownloadFrom
from xtr_gotenberg.version import CheckedVersionFetcher, StaticVersionFetcher, version_policy
from xtr_gotenberg.webhook import WebhookConfigurationRegistry

_DOC = MultipartFile(b"%PDF-doc", "doc.pdf")


def _builder(client: RecordingClient | None = None) -> DeletePdfBuilder:
    return DeletePdfBuilder(
        RecordingClient() if client is None else client,
        CheckedVersionFetcher(StaticVersionFetcher(version_policy.PINNED)),
        WebhookConfigurationRegistry({"billing": BILLING}),
    )


CONTRACT: Final = BuilderContract(
    "/forms/pdf/delete",
    _builder,
    node_arguments={
        "download_from": (DownloadFrom("https://example.com/a.pdf"),),
        "webhook_configuration": ("billing",),
    },
    required_field_setters={
        "files": lambda builder: builder.files(_DOC),
        "pages": lambda builder: builder.pages("2-3"),
    },
)


@pytest.mark.anyio
async def test_it_meets_its_route() -> None:
    await CONTRACT.assert_all()


def test_the_pages_to_remove_are_sent_as_given() -> None:
    assert _builder().pages("even").build_payload().body == {"pages": "even"}


def test_dropping_signatures_is_a_configuration_node() -> None:
    assert "drop_signatures" in DeletePdfBuilder.configuration_nodes()


def test_a_deletion_naming_no_page_is_refused_naming_the_setter() -> None:
    builder = _builder().files(_DOC)

    with pytest.raises(MissingRequiredFieldError, match=r"pages\(\)"):
        builder._validate()


@pytest.mark.anyio
async def test_generate_sends_the_pages_to_remove_to_the_delete_route() -> None:
    client = RecordingClient()

    _ = await _builder(client).files(_DOC).pages("last").generate()

    [(endpoint, payload)] = client.calls
    assert (endpoint, payload.body) == ("forms/pdf/delete", {"files": (_DOC,), "pages": "last"})
