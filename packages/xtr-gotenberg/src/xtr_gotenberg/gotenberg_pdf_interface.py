"""The builders of every Gotenberg route making or reading a PDF."""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol, runtime_checkable

if TYPE_CHECKING:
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

__all__ = ["GotenbergPdfInterface"]


@runtime_checkable
class GotenbergPdfInterface(Protocol):
    """Makes the builder of each Gotenberg route making or reading a PDF.

    Each call hands back a new builder, holding the defaults the application configured for
    its class and nothing else: a builder is made for one document, and never shared.

    A method is named after its route — :meth:`stamp_text` builds a request to
    ``forms/pdf/stamp-text`` — but for the routes reading a PDF that Gotenberg names after
    what they read, which the routes writing the same thing would be mistaken for:
    :meth:`read_metadata` reads ``forms/pdf/metadata``, :meth:`read_bookmarks`
    ``forms/pdf/bookmarks``, :meth:`list_attachments` ``forms/pdf/attachments`` and
    :meth:`read_form` ``forms/pdf/form``.
    """

    def html(self) -> HtmlPdfBuilder:
        """Return a new builder printing an HTML page to PDF through Chromium."""
        ...

    def url(self) -> UrlPdfBuilder:
        """Return a new builder printing the page at a URL to PDF through Chromium."""
        ...

    def markdown(self) -> MarkdownPdfBuilder:
        """Return a new builder printing Markdown files, laid out in an HTML page, to PDF."""
        ...

    def office(self) -> OfficePdfBuilder:
        """Return a new builder converting office documents to PDF through LibreOffice."""
        ...

    def merge(self) -> MergePdfBuilder:
        """Return a new builder merging PDFs into one."""
        ...

    def split(self) -> SplitPdfBuilder:
        """Return a new builder splitting each PDF into several."""
        ...

    def select(self) -> SelectPdfBuilder:
        """Return a new builder keeping some pages of each PDF."""
        ...

    def delete(self) -> DeletePdfBuilder:
        """Return a new builder removing pages from each PDF."""
        ...

    def insert(self) -> InsertPdfBuilder:
        """Return a new builder inserting the pages of another PDF into each PDF."""
        ...

    def compose(self) -> ComposePdfBuilder:
        """Return a new builder laying the pages of the PDFs out on new pages."""
        ...

    def rotate(self) -> RotatePdfBuilder:
        """Return a new builder turning the pages of each PDF."""
        ...

    def stamp_text(self) -> StampTextPdfBuilder:
        """Return a new builder stamping a line of text over the pages of each PDF."""
        ...

    def stamp_image(self) -> StampImagePdfBuilder:
        """Return a new builder stamping an image over the pages of each PDF."""
        ...

    def stamp_pdf(self) -> StampPdfPdfBuilder:
        """Return a new builder stamping a page of another PDF over the pages of each PDF."""
        ...

    def set_metadata(self) -> SetMetadataPdfBuilder:
        """Return a new builder writing the document information of each PDF."""
        ...

    def clear_metadata(self) -> ClearMetadataPdfBuilder:
        """Return a new builder clearing the metadata of each PDF."""
        ...

    def set_bookmarks(self) -> SetBookmarksPdfBuilder:
        """Return a new builder replacing the outline of each PDF."""
        ...

    def set_form(self) -> SetFormPdfBuilder:
        """Return a new builder filling the form fields of each PDF."""
        ...

    def flatten_form(self) -> FlattenFormPdfBuilder:
        """Return a new builder burning the form fields of each PDF into its pages."""
        ...

    def flatten_transparency(self) -> FlattenTransparencyPdfBuilder:
        """Return a new builder making the transparent content of each PDF opaque."""
        ...

    def convert_colors(self) -> ConvertColorsPdfBuilder:
        """Return a new builder converting the colors of each PDF to one color space."""
        ...

    def redact(self) -> RedactPdfBuilder:
        """Return a new builder redacting regions of the pages of each PDF."""
        ...

    def autotag(self) -> AutotagPdfBuilder:
        """Return a new builder tagging untagged PDFs."""
        ...

    def attach(self) -> AttachPdfBuilder:
        """Return a new builder embedding a file in each PDF."""
        ...

    def detach(self) -> DetachPdfBuilder:
        """Return a new builder removing an embedded file from each PDF."""
        ...

    def optimize(self) -> OptimizePdfBuilder:
        """Return a new builder shrinking each PDF."""
        ...

    def encrypt(self) -> EncryptPdfBuilder:
        """Return a new builder protecting each PDF with passwords."""
        ...

    def decrypt(self) -> DecryptPdfBuilder:
        """Return a new builder removing the encryption of each PDF."""
        ...

    def remediate(self) -> RemediatePdfBuilder:
        """Return a new builder repairing each PDF to a conformance profile."""
        ...

    def sign(self) -> SignPdfBuilder:
        """Return a new builder signing each PDF."""
        ...

    def timestamp(self) -> TimestampPdfBuilder:
        """Return a new builder timestamping each PDF."""
        ...

    def render(self) -> RenderPdfBuilder:
        """Return a new builder drawing the pages of each PDF as images."""
        ...

    def extract_attachments(self) -> ExtractAttachmentsPdfBuilder:
        """Return a new builder writing out the files embedded in each PDF."""
        ...

    def extract_text(self) -> ExtractTextPdfBuilder:
        """Return a new builder writing out the text of each PDF."""
        ...

    def pipe(self) -> PipePdfBuilder:
        """Return a new builder running PDF operations, one after the other, on the PDFs."""
        ...

    def info(self) -> InfoPdfBuilder:
        """Return a new builder reading the info of each PDF: its pages, version and make-up."""
        ...

    def read_metadata(self) -> ReadMetadataPdfBuilder:
        """Return a new builder reading the metadata of each PDF."""
        ...

    def read_bookmarks(self) -> ReadBookmarksPdfBuilder:
        """Return a new builder reading the bookmarks of each PDF."""
        ...

    def list_attachments(self) -> ListAttachmentsPdfBuilder:
        """Return a new builder listing the files embedded in each PDF."""
        ...

    def read_form(self) -> ReadFormPdfBuilder:
        """Return a new builder reading the form fields of each PDF."""
        ...

    def validate(self) -> ValidatePdfBuilder:
        """Return a new builder checking each PDF against a conformance profile."""
        ...
