"""The xtr-dependency-injection bundle for xtr-gotenberg, and its configuration.

:class:`GotenbergBundle` registers the facades an application makes documents through.
:class:`GotenbergConfig` says where Gotenberg is reached, the webhooks it delivers to, and
the defaults every builder starts from — one configuration per builder class, under
:class:`DefaultOptionsConfig`, holding a default for each option that builder lets be
configured.
"""

from __future__ import annotations

from ._factories import GOTENBERG_CHANNEL
from .attach_pdf_options_config import AttachPdfOptionsConfig
from .autotag_pdf_options_config import AutotagPdfOptionsConfig
from .clear_metadata_pdf_options_config import ClearMetadataPdfOptionsConfig
from .compose_pdf_options_config import ComposePdfOptionsConfig
from .convert_colors_pdf_options_config import ConvertColorsPdfOptionsConfig
from .decrypt_pdf_options_config import DecryptPdfOptionsConfig
from .default_options_config import DefaultOptionsConfig
from .delete_pdf_options_config import DeletePdfOptionsConfig
from .detach_pdf_options_config import DetachPdfOptionsConfig
from .encrypt_pdf_options_config import EncryptPdfOptionsConfig
from .extract_attachments_pdf_options_config import ExtractAttachmentsPdfOptionsConfig
from .extract_text_pdf_options_config import ExtractTextPdfOptionsConfig
from .flatten_form_pdf_options_config import FlattenFormPdfOptionsConfig
from .flatten_transparency_pdf_options_config import FlattenTransparencyPdfOptionsConfig
from .gotenberg_bundle import GotenbergBundle
from .gotenberg_config import GotenbergConfig
from .html_pdf_options_config import HtmlPdfOptionsConfig
from .html_screenshot_options_config import HtmlScreenshotOptionsConfig
from .info_pdf_options_config import InfoPdfOptionsConfig
from .insert_pdf_options_config import InsertPdfOptionsConfig
from .list_attachments_pdf_options_config import ListAttachmentsPdfOptionsConfig
from .markdown_pdf_options_config import MarkdownPdfOptionsConfig
from .markdown_screenshot_options_config import MarkdownScreenshotOptionsConfig
from .merge_pdf_options_config import MergePdfOptionsConfig
from .office_pdf_options_config import OfficePdfOptionsConfig
from .optimize_pdf_options_config import OptimizePdfOptionsConfig
from .pdf_default_options_config import PdfDefaultOptionsConfig
from .pipe_pdf_options_config import PipePdfOptionsConfig
from .read_bookmarks_pdf_options_config import ReadBookmarksPdfOptionsConfig
from .read_form_pdf_options_config import ReadFormPdfOptionsConfig
from .read_metadata_pdf_options_config import ReadMetadataPdfOptionsConfig
from .redact_pdf_options_config import RedactPdfOptionsConfig
from .remediate_pdf_options_config import RemediatePdfOptionsConfig
from .render_pdf_options_config import RenderPdfOptionsConfig
from .rotate_pdf_options_config import RotatePdfOptionsConfig
from .screenshot_default_options_config import ScreenshotDefaultOptionsConfig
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
from .url_screenshot_options_config import UrlScreenshotOptionsConfig
from .validate_pdf_options_config import ValidatePdfOptionsConfig
from .webhook_config import WebhookConfig

__all__ = [
    "GOTENBERG_CHANNEL",
    "AttachPdfOptionsConfig",
    "AutotagPdfOptionsConfig",
    "ClearMetadataPdfOptionsConfig",
    "ComposePdfOptionsConfig",
    "ConvertColorsPdfOptionsConfig",
    "DecryptPdfOptionsConfig",
    "DefaultOptionsConfig",
    "DeletePdfOptionsConfig",
    "DetachPdfOptionsConfig",
    "EncryptPdfOptionsConfig",
    "ExtractAttachmentsPdfOptionsConfig",
    "ExtractTextPdfOptionsConfig",
    "FlattenFormPdfOptionsConfig",
    "FlattenTransparencyPdfOptionsConfig",
    "GotenbergBundle",
    "GotenbergConfig",
    "HtmlPdfOptionsConfig",
    "HtmlScreenshotOptionsConfig",
    "InfoPdfOptionsConfig",
    "InsertPdfOptionsConfig",
    "ListAttachmentsPdfOptionsConfig",
    "MarkdownPdfOptionsConfig",
    "MarkdownScreenshotOptionsConfig",
    "MergePdfOptionsConfig",
    "OfficePdfOptionsConfig",
    "OptimizePdfOptionsConfig",
    "PdfDefaultOptionsConfig",
    "PipePdfOptionsConfig",
    "ReadBookmarksPdfOptionsConfig",
    "ReadFormPdfOptionsConfig",
    "ReadMetadataPdfOptionsConfig",
    "RedactPdfOptionsConfig",
    "RemediatePdfOptionsConfig",
    "RenderPdfOptionsConfig",
    "RotatePdfOptionsConfig",
    "ScreenshotDefaultOptionsConfig",
    "SelectPdfOptionsConfig",
    "SetBookmarksPdfOptionsConfig",
    "SetFormPdfOptionsConfig",
    "SetMetadataPdfOptionsConfig",
    "SignPdfOptionsConfig",
    "SplitPdfOptionsConfig",
    "StampImagePdfOptionsConfig",
    "StampPdfPdfOptionsConfig",
    "StampTextPdfOptionsConfig",
    "TimestampPdfOptionsConfig",
    "UrlPdfOptionsConfig",
    "UrlScreenshotOptionsConfig",
    "ValidatePdfOptionsConfig",
    "WebhookConfig",
]
