"""Makes the builder of each Gotenberg route making or reading a PDF."""

from __future__ import annotations

from typing import final, override

from xtr_gotenberg.builder.pdf import (
    AttachPdfBuilder,
    AutotagPdfBuilder,
    ClearMetadataPdfBuilder,
    ComposePdfBuilder,
    ConvertColorsPdfBuilder,
    DecryptPdfBuilder,
    DeletePdfBuilder,
    DetachPdfBuilder,
    EncryptPdfBuilder,
    ExtractAttachmentsPdfBuilder,
    ExtractTextPdfBuilder,
    FlattenFormPdfBuilder,
    FlattenTransparencyPdfBuilder,
    HtmlPdfBuilder,
    InfoPdfBuilder,
    InsertPdfBuilder,
    ListAttachmentsPdfBuilder,
    MarkdownPdfBuilder,
    MergePdfBuilder,
    OfficePdfBuilder,
    OptimizePdfBuilder,
    PipePdfBuilder,
    ReadBookmarksPdfBuilder,
    ReadFormPdfBuilder,
    ReadMetadataPdfBuilder,
    RedactPdfBuilder,
    RemediatePdfBuilder,
    RenderPdfBuilder,
    RotatePdfBuilder,
    SelectPdfBuilder,
    SetBookmarksPdfBuilder,
    SetFormPdfBuilder,
    SetMetadataPdfBuilder,
    SignPdfBuilder,
    SplitPdfBuilder,
    StampImagePdfBuilder,
    StampPdfPdfBuilder,
    StampTextPdfBuilder,
    TimestampPdfBuilder,
    UrlPdfBuilder,
    ValidatePdfBuilder,
)

from ._builder_facade import BuilderFacade
from .gotenberg_pdf_interface import GotenbergPdfInterface

__all__ = ["GotenbergPdf"]


@final
class GotenbergPdf(BuilderFacade, GotenbergPdfInterface):
    """Makes a new builder per call for each route making or reading a PDF.

    It holds only what every builder is made from — the client, the version fetcher, the
    webhooks, the asset directories, the template renderer, the logger — and the defaults
    the application configured, set on each builder before it is handed out. Each method
    is documented on :class:`GotenbergPdfInterface`.
    """

    __slots__ = ()

    @override
    def html(self) -> HtmlPdfBuilder:
        return self._content_builder(HtmlPdfBuilder)

    @override
    def url(self) -> UrlPdfBuilder:
        return self._content_builder(UrlPdfBuilder)

    @override
    def markdown(self) -> MarkdownPdfBuilder:
        return self._content_builder(MarkdownPdfBuilder)

    @override
    def office(self) -> OfficePdfBuilder:
        return self._webhook_builder(OfficePdfBuilder)

    @override
    def merge(self) -> MergePdfBuilder:
        return self._webhook_builder(MergePdfBuilder)

    @override
    def split(self) -> SplitPdfBuilder:
        return self._webhook_builder(SplitPdfBuilder)

    @override
    def select(self) -> SelectPdfBuilder:
        return self._webhook_builder(SelectPdfBuilder)

    @override
    def delete(self) -> DeletePdfBuilder:
        return self._webhook_builder(DeletePdfBuilder)

    @override
    def insert(self) -> InsertPdfBuilder:
        return self._webhook_builder(InsertPdfBuilder)

    @override
    def compose(self) -> ComposePdfBuilder:
        return self._webhook_builder(ComposePdfBuilder)

    @override
    def rotate(self) -> RotatePdfBuilder:
        return self._webhook_builder(RotatePdfBuilder)

    @override
    def stamp_text(self) -> StampTextPdfBuilder:
        return self._webhook_builder(StampTextPdfBuilder)

    @override
    def stamp_image(self) -> StampImagePdfBuilder:
        return self._webhook_builder(StampImagePdfBuilder)

    @override
    def stamp_pdf(self) -> StampPdfPdfBuilder:
        return self._webhook_builder(StampPdfPdfBuilder)

    @override
    def set_metadata(self) -> SetMetadataPdfBuilder:
        return self._webhook_builder(SetMetadataPdfBuilder)

    @override
    def clear_metadata(self) -> ClearMetadataPdfBuilder:
        return self._webhook_builder(ClearMetadataPdfBuilder)

    @override
    def set_bookmarks(self) -> SetBookmarksPdfBuilder:
        return self._webhook_builder(SetBookmarksPdfBuilder)

    @override
    def set_form(self) -> SetFormPdfBuilder:
        return self._webhook_builder(SetFormPdfBuilder)

    @override
    def flatten_form(self) -> FlattenFormPdfBuilder:
        return self._webhook_builder(FlattenFormPdfBuilder)

    @override
    def flatten_transparency(self) -> FlattenTransparencyPdfBuilder:
        return self._webhook_builder(FlattenTransparencyPdfBuilder)

    @override
    def convert_colors(self) -> ConvertColorsPdfBuilder:
        return self._webhook_builder(ConvertColorsPdfBuilder)

    @override
    def redact(self) -> RedactPdfBuilder:
        return self._webhook_builder(RedactPdfBuilder)

    @override
    def autotag(self) -> AutotagPdfBuilder:
        return self._webhook_builder(AutotagPdfBuilder)

    @override
    def attach(self) -> AttachPdfBuilder:
        return self._webhook_builder(AttachPdfBuilder)

    @override
    def detach(self) -> DetachPdfBuilder:
        return self._webhook_builder(DetachPdfBuilder)

    @override
    def optimize(self) -> OptimizePdfBuilder:
        return self._webhook_builder(OptimizePdfBuilder)

    @override
    def encrypt(self) -> EncryptPdfBuilder:
        return self._webhook_builder(EncryptPdfBuilder)

    @override
    def decrypt(self) -> DecryptPdfBuilder:
        return self._webhook_builder(DecryptPdfBuilder)

    @override
    def remediate(self) -> RemediatePdfBuilder:
        return self._webhook_builder(RemediatePdfBuilder)

    @override
    def sign(self) -> SignPdfBuilder:
        return self._webhook_builder(SignPdfBuilder)

    @override
    def timestamp(self) -> TimestampPdfBuilder:
        return self._webhook_builder(TimestampPdfBuilder)

    @override
    def render(self) -> RenderPdfBuilder:
        return self._webhook_builder(RenderPdfBuilder)

    @override
    def extract_attachments(self) -> ExtractAttachmentsPdfBuilder:
        return self._webhook_builder(ExtractAttachmentsPdfBuilder)

    @override
    def extract_text(self) -> ExtractTextPdfBuilder:
        return self._webhook_builder(ExtractTextPdfBuilder)

    @override
    def pipe(self) -> PipePdfBuilder:
        return self._webhook_builder(PipePdfBuilder)

    @override
    def info(self) -> InfoPdfBuilder:
        return self._read_builder(InfoPdfBuilder)

    @override
    def read_metadata(self) -> ReadMetadataPdfBuilder:
        return self._read_builder(ReadMetadataPdfBuilder)

    @override
    def read_bookmarks(self) -> ReadBookmarksPdfBuilder:
        return self._read_builder(ReadBookmarksPdfBuilder)

    @override
    def list_attachments(self) -> ListAttachmentsPdfBuilder:
        return self._read_builder(ListAttachmentsPdfBuilder)

    @override
    def read_form(self) -> ReadFormPdfBuilder:
        return self._read_builder(ReadFormPdfBuilder)

    @override
    def validate(self) -> ValidatePdfBuilder:
        return self._read_builder(ValidatePdfBuilder)
