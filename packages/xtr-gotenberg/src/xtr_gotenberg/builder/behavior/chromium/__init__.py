"""The behaviours the chromium builders share, each a mixin over a builder.

A page goes to Chromium as files under ``files``: :class:`ContentBehavior` gives the page,
:class:`HeaderFooterBehavior` the header and the footer printed on each page of a PDF, and
:class:`AssetBehavior` the images, fonts and style sheets the page loads by name. A part
given as a template is rendered when the document is asked for, the builder handed to the
template under :data:`BUILDER_CONTEXT_KEY`.

The others say how Chromium loads the page: :class:`CookieBehavior`,
:class:`CustomHttpHeadersBehavior` (extra headers, user agent),
:class:`EmulatedMediaTypeBehavior`, :class:`EmulatedMediaFeaturesBehavior`, what makes the
request fail (:class:`FailOnBehavior`), whether to wait for the network
(:class:`PerformanceModeBehavior`) and what to wait for before rendering
(:class:`WaitBeforeRenderingBehavior`).

:class:`PdfPagePropertiesBehavior` lays out the pages of a PDF,
:class:`ScreenshotPagePropertiesBehavior` the image of a screenshot, and
:class:`MarkdownFilesBehavior` gives the Markdown files a page shows.
"""

from __future__ import annotations

from ._part_behavior import BUILDER_CONTEXT_KEY
from .asset_behavior import AssetBehavior
from .content_behavior import ContentBehavior
from .cookie_behavior import CookieBehavior
from .custom_http_headers_behavior import CustomHttpHeadersBehavior
from .emulated_media_features_behavior import EmulatedMediaFeaturesBehavior
from .emulated_media_type_behavior import EmulatedMediaTypeBehavior
from .fail_on_behavior import FailOnBehavior
from .header_footer_behavior import HeaderFooterBehavior
from .markdown_files_behavior import MarkdownFilesBehavior
from .pdf_page_properties_behavior import PdfPagePropertiesBehavior
from .performance_mode_behavior import PerformanceModeBehavior
from .screenshot_page_properties_behavior import ScreenshotPagePropertiesBehavior
from .wait_before_rendering_behavior import WaitBeforeRenderingBehavior

__all__ = [
    "BUILDER_CONTEXT_KEY",
    "AssetBehavior",
    "ContentBehavior",
    "CookieBehavior",
    "CustomHttpHeadersBehavior",
    "EmulatedMediaFeaturesBehavior",
    "EmulatedMediaTypeBehavior",
    "FailOnBehavior",
    "HeaderFooterBehavior",
    "MarkdownFilesBehavior",
    "PdfPagePropertiesBehavior",
    "PerformanceModeBehavior",
    "ScreenshotPagePropertiesBehavior",
    "WaitBeforeRenderingBehavior",
]
