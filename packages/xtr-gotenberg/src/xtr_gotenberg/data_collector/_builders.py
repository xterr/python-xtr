"""The builder sending to each Gotenberg route, by name.

A call reaches the client as a route and a payload: the builder that made it is not handed
over. Each builder sends to a route of its own, though, so the route names it.
"""

from __future__ import annotations

from types import MappingProxyType
from typing import Final

__all__ = ["BUILDERS_BY_ROUTE"]

BUILDERS_BY_ROUTE: Final = MappingProxyType(
    {
        "forms/chromium/convert/html": "HtmlPdfBuilder",
        "forms/chromium/convert/markdown": "MarkdownPdfBuilder",
        "forms/chromium/convert/url": "UrlPdfBuilder",
        "forms/chromium/screenshot/html": "HtmlScreenshotBuilder",
        "forms/chromium/screenshot/markdown": "MarkdownScreenshotBuilder",
        "forms/chromium/screenshot/url": "UrlScreenshotBuilder",
        "forms/libreoffice/convert": "OfficePdfBuilder",
        "forms/pdf/attach": "AttachPdfBuilder",
        "forms/pdf/attachments": "ListAttachmentsPdfBuilder",
        "forms/pdf/autotag": "AutotagPdfBuilder",
        "forms/pdf/bookmarks": "ReadBookmarksPdfBuilder",
        "forms/pdf/clear-metadata": "ClearMetadataPdfBuilder",
        "forms/pdf/compose": "ComposePdfBuilder",
        "forms/pdf/convert-colors": "ConvertColorsPdfBuilder",
        "forms/pdf/decrypt": "DecryptPdfBuilder",
        "forms/pdf/delete": "DeletePdfBuilder",
        "forms/pdf/detach": "DetachPdfBuilder",
        "forms/pdf/encrypt": "EncryptPdfBuilder",
        "forms/pdf/extract-attachments": "ExtractAttachmentsPdfBuilder",
        "forms/pdf/extract-text": "ExtractTextPdfBuilder",
        "forms/pdf/flatten-form": "FlattenFormPdfBuilder",
        "forms/pdf/flatten-transparency": "FlattenTransparencyPdfBuilder",
        "forms/pdf/form": "ReadFormPdfBuilder",
        "forms/pdf/info": "InfoPdfBuilder",
        "forms/pdf/insert": "InsertPdfBuilder",
        "forms/pdf/merge": "MergePdfBuilder",
        "forms/pdf/metadata": "ReadMetadataPdfBuilder",
        "forms/pdf/optimize": "OptimizePdfBuilder",
        "forms/pdf/pipe": "PipePdfBuilder",
        "forms/pdf/redact": "RedactPdfBuilder",
        "forms/pdf/remediate": "RemediatePdfBuilder",
        "forms/pdf/render": "RenderPdfBuilder",
        "forms/pdf/rotate": "RotatePdfBuilder",
        "forms/pdf/select": "SelectPdfBuilder",
        "forms/pdf/set-bookmarks": "SetBookmarksPdfBuilder",
        "forms/pdf/set-form": "SetFormPdfBuilder",
        "forms/pdf/set-metadata": "SetMetadataPdfBuilder",
        "forms/pdf/sign": "SignPdfBuilder",
        "forms/pdf/split": "SplitPdfBuilder",
        "forms/pdf/stamp-image": "StampImagePdfBuilder",
        "forms/pdf/stamp-pdf": "StampPdfPdfBuilder",
        "forms/pdf/stamp-text": "StampTextPdfBuilder",
        "forms/pdf/timestamp": "TimestampPdfBuilder",
        "forms/pdf/validate": "ValidatePdfBuilder",
    }
)
"""Each route's builder class, by its name; the tests hold it to the builders' own routes."""
