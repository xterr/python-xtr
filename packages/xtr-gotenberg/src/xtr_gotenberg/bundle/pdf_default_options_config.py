"""The defaults of the builder of each route making or reading a PDF."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import final

from .attach_pdf_options_config import AttachPdfOptionsConfig
from .autotag_pdf_options_config import AutotagPdfOptionsConfig
from .clear_metadata_pdf_options_config import ClearMetadataPdfOptionsConfig
from .compose_pdf_options_config import ComposePdfOptionsConfig
from .convert_colors_pdf_options_config import ConvertColorsPdfOptionsConfig
from .decrypt_pdf_options_config import DecryptPdfOptionsConfig
from .delete_pdf_options_config import DeletePdfOptionsConfig
from .detach_pdf_options_config import DetachPdfOptionsConfig
from .encrypt_pdf_options_config import EncryptPdfOptionsConfig
from .extract_attachments_pdf_options_config import ExtractAttachmentsPdfOptionsConfig
from .extract_text_pdf_options_config import ExtractTextPdfOptionsConfig
from .flatten_form_pdf_options_config import FlattenFormPdfOptionsConfig
from .flatten_transparency_pdf_options_config import FlattenTransparencyPdfOptionsConfig
from .html_pdf_options_config import HtmlPdfOptionsConfig
from .info_pdf_options_config import InfoPdfOptionsConfig
from .insert_pdf_options_config import InsertPdfOptionsConfig
from .list_attachments_pdf_options_config import ListAttachmentsPdfOptionsConfig
from .markdown_pdf_options_config import MarkdownPdfOptionsConfig
from .merge_pdf_options_config import MergePdfOptionsConfig
from .office_pdf_options_config import OfficePdfOptionsConfig
from .optimize_pdf_options_config import OptimizePdfOptionsConfig
from .pipe_pdf_options_config import PipePdfOptionsConfig
from .read_bookmarks_pdf_options_config import ReadBookmarksPdfOptionsConfig
from .read_form_pdf_options_config import ReadFormPdfOptionsConfig
from .read_metadata_pdf_options_config import ReadMetadataPdfOptionsConfig
from .redact_pdf_options_config import RedactPdfOptionsConfig
from .remediate_pdf_options_config import RemediatePdfOptionsConfig
from .render_pdf_options_config import RenderPdfOptionsConfig
from .rotate_pdf_options_config import RotatePdfOptionsConfig
from .select_pdf_options_config import SelectPdfOptionsConfig
from .set_bookmarks_pdf_options_config import SetBookmarksPdfOptionsConfig
from .set_form_pdf_options_config import SetFormPdfOptionsConfig
from .set_metadata_pdf_options_config import SetMetadataPdfOptionsConfig
from .sign_pdf_options_config import SignPdfOptionsConfig
from .split_pdf_options_config import SplitPdfOptionsConfig
from .stamp_image_pdf_options_config import StampImagePdfOptionsConfig
from .stamp_pdf_pdf_options_config import StampPdfPdfOptionsConfig
from .stamp_text_pdf_options_config import StampTextPdfOptionsConfig
from .timestamp_pdf_options_config import TimestampPdfOptionsConfig
from .url_pdf_options_config import UrlPdfOptionsConfig
from .validate_pdf_options_config import ValidatePdfOptionsConfig

__all__ = ["PdfDefaultOptionsConfig"]


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class PdfDefaultOptionsConfig:
    """The defaults of the builder of each route making or reading a PDF.

    One field per method of :class:`~xtr_gotenberg.GotenbergPdf`, named after it, holding the
    defaults every builder that method makes starts from; with nothing configured, none.
    """

    html: HtmlPdfOptionsConfig = field(default_factory=HtmlPdfOptionsConfig)
    url: UrlPdfOptionsConfig = field(default_factory=UrlPdfOptionsConfig)
    markdown: MarkdownPdfOptionsConfig = field(default_factory=MarkdownPdfOptionsConfig)
    office: OfficePdfOptionsConfig = field(default_factory=OfficePdfOptionsConfig)
    merge: MergePdfOptionsConfig = field(default_factory=MergePdfOptionsConfig)
    split: SplitPdfOptionsConfig = field(default_factory=SplitPdfOptionsConfig)
    select: SelectPdfOptionsConfig = field(default_factory=SelectPdfOptionsConfig)
    delete: DeletePdfOptionsConfig = field(default_factory=DeletePdfOptionsConfig)
    insert: InsertPdfOptionsConfig = field(default_factory=InsertPdfOptionsConfig)
    compose: ComposePdfOptionsConfig = field(default_factory=ComposePdfOptionsConfig)
    rotate: RotatePdfOptionsConfig = field(default_factory=RotatePdfOptionsConfig)
    stamp_text: StampTextPdfOptionsConfig = field(default_factory=StampTextPdfOptionsConfig)
    stamp_image: StampImagePdfOptionsConfig = field(default_factory=StampImagePdfOptionsConfig)
    stamp_pdf: StampPdfPdfOptionsConfig = field(default_factory=StampPdfPdfOptionsConfig)
    set_metadata: SetMetadataPdfOptionsConfig = field(default_factory=SetMetadataPdfOptionsConfig)
    clear_metadata: ClearMetadataPdfOptionsConfig = field(
        default_factory=ClearMetadataPdfOptionsConfig
    )
    set_bookmarks: SetBookmarksPdfOptionsConfig = field(
        default_factory=SetBookmarksPdfOptionsConfig
    )
    set_form: SetFormPdfOptionsConfig = field(default_factory=SetFormPdfOptionsConfig)
    flatten_form: FlattenFormPdfOptionsConfig = field(default_factory=FlattenFormPdfOptionsConfig)
    flatten_transparency: FlattenTransparencyPdfOptionsConfig = field(
        default_factory=FlattenTransparencyPdfOptionsConfig
    )
    convert_colors: ConvertColorsPdfOptionsConfig = field(
        default_factory=ConvertColorsPdfOptionsConfig
    )
    redact: RedactPdfOptionsConfig = field(default_factory=RedactPdfOptionsConfig)
    autotag: AutotagPdfOptionsConfig = field(default_factory=AutotagPdfOptionsConfig)
    attach: AttachPdfOptionsConfig = field(default_factory=AttachPdfOptionsConfig)
    detach: DetachPdfOptionsConfig = field(default_factory=DetachPdfOptionsConfig)
    optimize: OptimizePdfOptionsConfig = field(default_factory=OptimizePdfOptionsConfig)
    encrypt: EncryptPdfOptionsConfig = field(default_factory=EncryptPdfOptionsConfig)
    decrypt: DecryptPdfOptionsConfig = field(default_factory=DecryptPdfOptionsConfig)
    remediate: RemediatePdfOptionsConfig = field(default_factory=RemediatePdfOptionsConfig)
    sign: SignPdfOptionsConfig = field(default_factory=SignPdfOptionsConfig)
    timestamp: TimestampPdfOptionsConfig = field(default_factory=TimestampPdfOptionsConfig)
    render: RenderPdfOptionsConfig = field(default_factory=RenderPdfOptionsConfig)
    extract_attachments: ExtractAttachmentsPdfOptionsConfig = field(
        default_factory=ExtractAttachmentsPdfOptionsConfig
    )
    extract_text: ExtractTextPdfOptionsConfig = field(default_factory=ExtractTextPdfOptionsConfig)
    pipe: PipePdfOptionsConfig = field(default_factory=PipePdfOptionsConfig)
    info: InfoPdfOptionsConfig = field(default_factory=InfoPdfOptionsConfig)
    read_metadata: ReadMetadataPdfOptionsConfig = field(
        default_factory=ReadMetadataPdfOptionsConfig
    )
    read_bookmarks: ReadBookmarksPdfOptionsConfig = field(
        default_factory=ReadBookmarksPdfOptionsConfig
    )
    list_attachments: ListAttachmentsPdfOptionsConfig = field(
        default_factory=ListAttachmentsPdfOptionsConfig
    )
    read_form: ReadFormPdfOptionsConfig = field(default_factory=ReadFormPdfOptionsConfig)
    validate: ValidatePdfOptionsConfig = field(default_factory=ValidatePdfOptionsConfig)
