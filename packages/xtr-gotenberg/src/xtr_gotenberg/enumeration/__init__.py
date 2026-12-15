"""The values Gotenberg takes from a set, and the choices a builder makes among its own.

Each enumeration sent to Gotenberg holds exactly the values Gotenberg 9.14 accepts, written as
it reads them, so a member is sent as is: ``str(PaperSize.LETTER)`` is ``"Letter"``. A value
outside the set cannot be built, and never reaches Gotenberg to be refused there.
"""

from __future__ import annotations

from .attachment_relationship import AttachmentRelationship
from .color_target import ColorTarget
from .console_message_type import ConsoleMessageType
from .cookie_same_site import CookieSameSite
from .disposition import Disposition
from .emulated_media_type import EmulatedMediaType
from .encryption_algorithm import EncryptionAlgorithm
from .encryption_permission import EncryptionPermission
from .extract_text_format import ExtractTextFormat
from .factur_x_level import FacturXLevel
from .file_bookmark_label import FileBookmarkLabel
from .file_order import FileOrder
from .http_method import HttpMethod
from .image_resolution_dpi import ImageResolutionDpi
from .initial_view import InitialView
from .libre_office_extension import LibreOfficeExtension
from .magnification import Magnification
from .native_pdfa import NativePdfa
from .native_pdfua import NativePdfua
from .page_layout import PageLayout
from .paper_size import PaperSize
from .paper_size_interface import PaperSizeInterface
from .remediation_profile import RemediationProfile
from .render_format import RenderFormat
from .screenshot_format import ScreenshotFormat
from .stage_operation import StageOperation
from .stamp_image_extension import StampImageExtension
from .stamp_position import StampPosition
from .standard_font import StandardFont
from .unit import Unit

__all__ = [
    "AttachmentRelationship",
    "ColorTarget",
    "ConsoleMessageType",
    "CookieSameSite",
    "Disposition",
    "EmulatedMediaType",
    "EncryptionAlgorithm",
    "EncryptionPermission",
    "ExtractTextFormat",
    "FacturXLevel",
    "FileBookmarkLabel",
    "FileOrder",
    "HttpMethod",
    "ImageResolutionDpi",
    "InitialView",
    "LibreOfficeExtension",
    "Magnification",
    "NativePdfa",
    "NativePdfua",
    "PageLayout",
    "PaperSize",
    "PaperSizeInterface",
    "RemediationProfile",
    "RenderFormat",
    "ScreenshotFormat",
    "StageOperation",
    "StampImageExtension",
    "StampPosition",
    "StandardFont",
    "Unit",
]
