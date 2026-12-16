"""The behaviours of a conversion of office documents through LibreOffice.

Each is a mixin over :class:`~xtr_gotenberg.builder.BuilderInterface`, writing the fields
of the LibreOffice route under the names Gotenberg reads: :class:`PagePropertiesBehavior`
for how a document is opened and the pages it is exported to, :class:`ExportBehavior` for
what is exported beside them, :class:`ImagesBehavior` for its pictures,
:class:`NativeWatermarkBehavior` for a watermark, :class:`NativePdfFormatsBehavior` for
PDF/A and PDF/UA, and :class:`ViewerPreferencesBehavior` for how a reader opens the PDF.
"""

from __future__ import annotations

from .export_behavior import ExportBehavior
from .images_behavior import ImagesBehavior
from .native_pdf_formats_behavior import NativePdfFormatsBehavior
from .native_watermark_behavior import NativeWatermarkBehavior
from .page_properties_behavior import PagePropertiesBehavior
from .viewer_preferences_behavior import ViewerPreferencesBehavior

__all__ = [
    "ExportBehavior",
    "ImagesBehavior",
    "NativePdfFormatsBehavior",
    "NativeWatermarkBehavior",
    "PagePropertiesBehavior",
    "ViewerPreferencesBehavior",
]
