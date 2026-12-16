from __future__ import annotations

from typing import TYPE_CHECKING, Final

import pytest
from xtr_http_client_contracts import MultipartFile

from tests.support.recording_client import RecordingClient
from xtr_gotenberg.builder import AbstractJsonBuilder
from xtr_gotenberg.builder.pdf.info_pdf_builder import InfoPdfBuilder
from xtr_gotenberg.builder.pdf.list_attachments_pdf_builder import ListAttachmentsPdfBuilder
from xtr_gotenberg.builder.pdf.read_bookmarks_pdf_builder import ReadBookmarksPdfBuilder
from xtr_gotenberg.builder.pdf.read_form_pdf_builder import ReadFormPdfBuilder
from xtr_gotenberg.builder.pdf.read_metadata_pdf_builder import ReadMetadataPdfBuilder
from xtr_gotenberg.builder.pdf.validate_pdf_builder import ValidatePdfBuilder
from xtr_gotenberg.exception import InvalidBuilderConfigurationError, MissingRequiredFieldError
from xtr_gotenberg.version import CheckedVersionFetcher, StaticVersionFetcher, version_policy

if TYPE_CHECKING:
    from xtr_gotenberg.builder.pdf._read_route import ReadRouteBuilder

_PLANTED: Final = "planted-read-password"

_READ_ROUTE_BUILDERS: Final = pytest.mark.parametrize(
    "builder_class",
    [
        InfoPdfBuilder,
        ReadMetadataPdfBuilder,
        ReadBookmarksPdfBuilder,
        ListAttachmentsPdfBuilder,
        ReadFormPdfBuilder,
        ValidatePdfBuilder,
    ],
)


def _builder(
    builder_class: type[ReadRouteBuilder], client: RecordingClient | None = None
) -> ReadRouteBuilder:
    return builder_class(
        RecordingClient() if client is None else client,
        CheckedVersionFetcher(StaticVersionFetcher(version_policy.PINNED)),
    )


@_READ_ROUTE_BUILDERS
def test_it_answers_with_what_it_reads_rather_than_with_a_file(
    builder_class: type[ReadRouteBuilder],
) -> None:
    assert isinstance(_builder(builder_class), AbstractJsonBuilder)


@_READ_ROUTE_BUILDERS
def test_the_password_opening_the_pdfs_is_sent_as_given(
    builder_class: type[ReadRouteBuilder],
) -> None:
    builder = _builder(builder_class).password(_PLANTED)

    assert builder.build_payload().body == {"password": _PLANTED}


@_READ_ROUTE_BUILDERS
def test_the_password_is_not_configurable_so_no_configuration_holds_it(
    builder_class: type[ReadRouteBuilder],
) -> None:
    assert "password" not in builder_class.configuration_nodes()


@_READ_ROUTE_BUILDERS
def test_the_password_stays_out_of_the_repr_of_the_builder_and_its_body(
    builder_class: type[ReadRouteBuilder],
) -> None:
    builder = _builder(builder_class).password(_PLANTED)

    assert _PLANTED not in repr(builder) + repr(builder.get_body_bag())


@_READ_ROUTE_BUILDERS
def test_it_offers_no_webhook_as_gotenberg_refuses_one_on_a_read_route(
    builder_class: type[ReadRouteBuilder],
) -> None:
    offered = [
        name
        for name in ("webhook_url", "webhook_extra_headers", "webhook_configuration")
        if hasattr(builder_class, name)
    ]

    assert offered == []


@_READ_ROUTE_BUILDERS
def test_it_offers_neither_a_file_name_nor_a_processor_as_it_makes_no_file(
    builder_class: type[ReadRouteBuilder],
) -> None:
    offered = [name for name in ("file_name", "processor") if hasattr(builder_class, name)]

    assert offered == []


@_READ_ROUTE_BUILDERS
@pytest.mark.anyio
async def test_asking_for_the_answer_at_a_webhook_is_refused_and_nothing_is_sent(
    builder_class: type[ReadRouteBuilder],
) -> None:
    client = RecordingClient()
    builder = _builder(builder_class, client).files(MultipartFile(b"%PDF-doc", "doc.pdf"))

    with pytest.raises(InvalidBuilderConfigurationError, match=r"generate\(\)"):
        _ = await builder.generate_async()

    assert client.calls == []


@_READ_ROUTE_BUILDERS
@pytest.mark.anyio
async def test_a_request_without_a_pdf_is_refused_and_nothing_is_sent(
    builder_class: type[ReadRouteBuilder],
) -> None:
    client = RecordingClient()

    with pytest.raises(MissingRequiredFieldError, match=r"files\(\)"):
        _ = await _builder(builder_class, client).password(_PLANTED).generate()

    assert client.calls == []


@_READ_ROUTE_BUILDERS
def test_it_reads_pdfs_only(builder_class: type[ReadRouteBuilder]) -> None:
    with pytest.raises(InvalidBuilderConfigurationError, match=r"\.pdf"):
        _ = _builder(builder_class).files(MultipartFile(b"PK", "notes.docx"))
