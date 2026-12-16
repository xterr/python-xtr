from __future__ import annotations

import json
from typing import TYPE_CHECKING, Final, get_protocol_members

import pytest

from tests.support.facade_services import FacadeServices
from xtr_gotenberg import GotenbergPdf, GotenbergPdfInterface
from xtr_gotenberg.builder import pdf
from xtr_gotenberg.configurator import BuilderConfigurator
from xtr_gotenberg.value_object import DownloadFrom

if TYPE_CHECKING:
    from collections.abc import Callable

    from xtr_gotenberg.builder import AbstractBuilder

type _Make = Callable[[GotenbergPdf], AbstractBuilder[object, object]]

_ROUTES: Final[tuple[tuple[_Make, type[AbstractBuilder[object, object]], str], ...]] = (
    (GotenbergPdf.html, pdf.HtmlPdfBuilder, "forms/chromium/convert/html"),
    (GotenbergPdf.url, pdf.UrlPdfBuilder, "forms/chromium/convert/url"),
    (GotenbergPdf.markdown, pdf.MarkdownPdfBuilder, "forms/chromium/convert/markdown"),
    (GotenbergPdf.office, pdf.OfficePdfBuilder, "forms/libreoffice/convert"),
    (GotenbergPdf.merge, pdf.MergePdfBuilder, "forms/pdf/merge"),
    (GotenbergPdf.split, pdf.SplitPdfBuilder, "forms/pdf/split"),
    (GotenbergPdf.select, pdf.SelectPdfBuilder, "forms/pdf/select"),
    (GotenbergPdf.delete, pdf.DeletePdfBuilder, "forms/pdf/delete"),
    (GotenbergPdf.insert, pdf.InsertPdfBuilder, "forms/pdf/insert"),
    (GotenbergPdf.compose, pdf.ComposePdfBuilder, "forms/pdf/compose"),
    (GotenbergPdf.rotate, pdf.RotatePdfBuilder, "forms/pdf/rotate"),
    (GotenbergPdf.stamp_text, pdf.StampTextPdfBuilder, "forms/pdf/stamp-text"),
    (GotenbergPdf.stamp_image, pdf.StampImagePdfBuilder, "forms/pdf/stamp-image"),
    (GotenbergPdf.stamp_pdf, pdf.StampPdfPdfBuilder, "forms/pdf/stamp-pdf"),
    (GotenbergPdf.set_metadata, pdf.SetMetadataPdfBuilder, "forms/pdf/set-metadata"),
    (GotenbergPdf.clear_metadata, pdf.ClearMetadataPdfBuilder, "forms/pdf/clear-metadata"),
    (GotenbergPdf.set_bookmarks, pdf.SetBookmarksPdfBuilder, "forms/pdf/set-bookmarks"),
    (GotenbergPdf.set_form, pdf.SetFormPdfBuilder, "forms/pdf/set-form"),
    (GotenbergPdf.flatten_form, pdf.FlattenFormPdfBuilder, "forms/pdf/flatten-form"),
    (
        GotenbergPdf.flatten_transparency,
        pdf.FlattenTransparencyPdfBuilder,
        "forms/pdf/flatten-transparency",
    ),
    (GotenbergPdf.convert_colors, pdf.ConvertColorsPdfBuilder, "forms/pdf/convert-colors"),
    (GotenbergPdf.redact, pdf.RedactPdfBuilder, "forms/pdf/redact"),
    (GotenbergPdf.autotag, pdf.AutotagPdfBuilder, "forms/pdf/autotag"),
    (GotenbergPdf.attach, pdf.AttachPdfBuilder, "forms/pdf/attach"),
    (GotenbergPdf.detach, pdf.DetachPdfBuilder, "forms/pdf/detach"),
    (GotenbergPdf.optimize, pdf.OptimizePdfBuilder, "forms/pdf/optimize"),
    (GotenbergPdf.encrypt, pdf.EncryptPdfBuilder, "forms/pdf/encrypt"),
    (GotenbergPdf.decrypt, pdf.DecryptPdfBuilder, "forms/pdf/decrypt"),
    (GotenbergPdf.remediate, pdf.RemediatePdfBuilder, "forms/pdf/remediate"),
    (GotenbergPdf.sign, pdf.SignPdfBuilder, "forms/pdf/sign"),
    (GotenbergPdf.timestamp, pdf.TimestampPdfBuilder, "forms/pdf/timestamp"),
    (GotenbergPdf.render, pdf.RenderPdfBuilder, "forms/pdf/render"),
    (
        GotenbergPdf.extract_attachments,
        pdf.ExtractAttachmentsPdfBuilder,
        "forms/pdf/extract-attachments",
    ),
    (GotenbergPdf.extract_text, pdf.ExtractTextPdfBuilder, "forms/pdf/extract-text"),
    (GotenbergPdf.pipe, pdf.PipePdfBuilder, "forms/pdf/pipe"),
    (GotenbergPdf.info, pdf.InfoPdfBuilder, "forms/pdf/info"),
    (GotenbergPdf.read_metadata, pdf.ReadMetadataPdfBuilder, "forms/pdf/metadata"),
    (GotenbergPdf.read_bookmarks, pdf.ReadBookmarksPdfBuilder, "forms/pdf/bookmarks"),
    (GotenbergPdf.list_attachments, pdf.ListAttachmentsPdfBuilder, "forms/pdf/attachments"),
    (GotenbergPdf.read_form, pdf.ReadFormPdfBuilder, "forms/pdf/form"),
    (GotenbergPdf.validate, pdf.ValidatePdfBuilder, "forms/pdf/validate"),
)
"""Each method of the facade, the builder it makes, and the route that builder sends to."""

_IDS: Final = [make.__name__ for make, _, _ in _ROUTES]
_MAKES: Final = [make for make, _, _ in _ROUTES]
_BUILDERS: Final = [(make, builder_class) for make, builder_class, _ in _ROUTES]
_DOWNLOAD: Final = DownloadFrom("https://example.com/a.pdf")


def test_the_routes_cover_every_method_of_the_interface() -> None:
    assert sorted(_IDS) == sorted(get_protocol_members(GotenbergPdfInterface))


def test_the_routes_cover_every_pdf_builder() -> None:
    assert sorted(builder_class.__name__ for _, builder_class, _ in _ROUTES) == sorted(pdf.__all__)


def test_it_is_a_pdf_facade() -> None:
    assert isinstance(FacadeServices().gotenberg_pdf(), GotenbergPdfInterface)


@pytest.mark.parametrize(("make", "builder_class", "endpoint"), _ROUTES, ids=_IDS)
def test_each_method_makes_the_builder_of_its_route(
    make: _Make, builder_class: type[AbstractBuilder[object, object]], endpoint: str
) -> None:
    builder = make(FacadeServices().gotenberg_pdf())

    assert (type(builder), builder._endpoint) == (builder_class, endpoint)


@pytest.mark.parametrize("make", _MAKES, ids=_IDS)
def test_each_call_makes_a_new_builder(make: _Make) -> None:
    facade = FacadeServices().gotenberg_pdf()

    assert make(facade) is not make(facade)


@pytest.mark.parametrize("make", _MAKES, ids=_IDS)
def test_each_builder_is_made_from_the_client_of_the_facade(make: _Make) -> None:
    services = FacadeServices()

    builder = make(services.gotenberg_pdf())

    assert (builder._client, builder._version_fetcher, builder._logger) == (
        services.client,
        services.version_fetcher,
        services.logger,
    )


@pytest.mark.parametrize(("make", "builder_class"), _BUILDERS, ids=_IDS)
def test_each_builder_takes_the_defaults_configured_for_its_class(
    make: _Make, builder_class: type[AbstractBuilder[object, object]]
) -> None:
    configurator = BuilderConfigurator({builder_class: {"download_from": (_DOWNLOAD,)}})

    body = make(FacadeServices().gotenberg_pdf(configurator)).build_payload().body

    assert json.loads(str(body["downloadFrom"])) == [_DOWNLOAD.to_json()]


def test_a_merge_drops_signatures_when_configured_to() -> None:
    configurator = BuilderConfigurator({pdf.MergePdfBuilder: {"drop_signatures": True}})

    builder = FacadeServices().gotenberg_pdf(configurator).merge()

    assert builder.build_payload().body == {"dropSignatures": "true"}
