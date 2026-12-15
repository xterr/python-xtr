"""What the Gotenberg 9.14.0 OpenAPI document leaves to prose, read from Gotenberg's source.

The OpenAPI snapshot names every route, form field, header and answer, but gives the values an
enumerated field takes, the shape of a JSON field and the rules of the stages only in prose.
Each fact below is read from the file it names at the tag ``v9.14.0`` of
``github.com/gotenberg/gotenberg`` (or, where it says so, of the ``litho`` module that tag
pins), so the field table is rebuilt from the snapshot alone.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Final

__all__ = [
    "ENUMERATIONS",
    "JSON_TYPES",
    "LAST_STAGES",
    "LITHO",
    "ONCE_STAGES",
    "SOURCE",
    "STAGE_FILE_OPTIONS",
    "STAGE_OPTIONS",
    "Enumeration",
]

SOURCE: Final = "github.com/gotenberg/gotenberg@v9.14.0"
LITHO: Final = "github.com/gotenberg/litho@v0.0.27"


@dataclass(frozen=True, slots=True)
class Enumeration:
    """The values one setting takes, where they are read from and what takes them."""

    values: tuple[str, ...] | tuple[int, ...]
    source: str
    fields: tuple[str, ...]
    """Form fields taking one of the values, as ``<field>`` or ``<route>:<field>``."""
    elsewhere: tuple[str, ...] = ()
    """Where else a value is taken: a key inside a JSON field, a header, a file name."""


# Written as Api.Extensions lists them, a word apart, rather than as 131 one-line items.
_LIBREOFFICE_EXTENSIONS: Final = (  # noqa: SIM905 — the list above, kept readable
    ".123 .602 .abw .bib .bmp .cdr .cgm .cmx .csv .cwk .dbf .dif .doc .docm .docx .dot .dotm "
    ".dotx .dxf .emf .eps .fodg .fodp .fods .fodt .fopd .gif .htm .html .hwp .jpeg .jpg .key "
    ".ltx .lwp .mcw .met .mml .mw .numbers .odd .odg .odm .odp .ods .odt .otg .oth .otp .ots "
    ".ott .pages .pbm .pcd .pct .pcx .pdb .pdf .pgm .png .pot .potm .potx .ppm .pps .ppsm .ppsx "
    ".ppt .pptm .pptx .psd .psw .pub .pwp .pxl .ras .rtf .sda .sdc .sdd .sdp .sdw .sgl .slk "
    ".smf .stc .std .sti .stw .svg .svm .swf .sxc .sxd .sxg .sxi .sxm .sxw .tga .tif .tiff .txt "
    ".uof .uop .uos .uot .vdx .vor .vsd .vsdm .vsdx .wb2 .wk1 .wks .wmf .wpd .wpg .wps .xbm "
    ".xhtml .xls .xlsb .xlsm .xlsx .xlt .xltm .xltx .xlw .xml .xpm .zabw"
).split()

_STAGE_OPERATIONS: Final = (
    "merge",
    "split",
    "select",
    "delete",
    "insert",
    "rotate",
    "stamp-text",
    "stamp-image",
    "stamp-pdf",
    "compose",
    "set-metadata",
    "clear-metadata",
    "set-bookmarks",
    "set-form",
    "flatten-form",
    "flatten-transparency",
    "convert-colors",
    "redact",
    "autotag",
    "attach",
    "detach",
    "optimize",
    "encrypt",
    "decrypt",
    "remediate",
    "sign",
    "timestamp",
    "render",
    "extract-attachments",
    "extract-text",
)

ENUMERATIONS: Final[dict[str, Enumeration]] = {
    "PaperSize": Enumeration(
        ("A0", "A1", "A2", "A3", "A4", "A5", "B4", "B5", "Letter", "Legal", "Tabloid"),
        "pkg/modules/api/formdata.go (PaperSizeNames; matched in any case)",
        ("paperSize",),
    ),
    "Unit": Enumeration(
        ("pt", "px", "in", "mm", "cm", "pc"),
        "pkg/modules/api/formdata.go (inchesPerUnit; a bare number is inches)",
        (),
        ("the suffix of paperWidth, paperHeight and the margin* lengths",),
    ),
    "EmulatedMediaType": Enumeration(
        ("screen", "print"),
        "pkg/modules/chromium/routes.go (emulatedMediaType)",
        ("emulatedMediaType",),
    ),
    "ConsoleMessageType": Enumeration(
        ("log", "debug", "info", "warning", "error", "assert"),
        "pkg/modules/chromium/events.go (consoleMessageTypes)",
        (),
        ("the items of failOnConsoleMessageTypes",),
    ),
    "CookieSameSite": Enumeration(
        ("Strict", "Lax", "None"),
        "pkg/modules/chromium/routes.go (cookies; matched in any case)",
        (),
        ("the sameSite key of a cookies item",),
    ),
    "ScreenshotFormat": Enumeration(
        ("png", "jpeg", "webp"),
        "pkg/modules/chromium/routes.go (format)",
        (
            "/forms/chromium/screenshot/html:format",
            "/forms/chromium/screenshot/markdown:format",
            "/forms/chromium/screenshot/url:format",
        ),
    ),
    "InitialView": Enumeration(
        ("default", "outline", "thumbnails"),
        "pkg/modules/libreoffice/formvalues.go (initialViews)",
        ("initialView",),
    ),
    "Magnification": Enumeration(
        ("default", "fitWindow", "fitWidth", "fitVisible", "zoom"),
        "pkg/modules/libreoffice/formvalues.go (magnifications)",
        ("magnification",),
    ),
    "PageLayout": Enumeration(
        ("default", "singlePage", "oneColumn", "twoColumnRight"),
        "pkg/modules/libreoffice/formvalues.go (pageLayouts)",
        ("pageLayout",),
    ),
    "ImageResolutionDpi": Enumeration(
        (75, 150, 300, 600, 1200),
        "pkg/modules/libreoffice/routes.go (nativeMaxImageResolution, api.OneOf)",
        ("nativeMaxImageResolution",),
    ),
    "NativePdfa": Enumeration(
        ("PDF/A-1b", "PDF/A-2b", "PDF/A-3b", "PDF/A-4"),
        "pkg/modules/libreoffice/api/libreoffice.go (pdfVersions)",
        ("nativePdfa",),
    ),
    "NativePdfua": Enumeration(
        ("PDF/UA-1",),
        "pkg/modules/libreoffice/routes.go (nativePdfua)",
        ("nativePdfua",),
    ),
    "LibreOfficeExtension": Enumeration(
        tuple(_LIBREOFFICE_EXTENSIONS),
        "pkg/modules/libreoffice/api/api.go (Api.Extensions; other files are skipped)",
        (),
        ("the extension of a file /forms/libreoffice/convert converts",),
    ),
    "RemediationProfile": Enumeration(
        (
            "PDF/A-1a",
            "PDF/A-1b",
            "PDF/A-2a",
            "PDF/A-2b",
            "PDF/A-2u",
            "PDF/A-3a",
            "PDF/A-3b",
            "PDF/A-3u",
            "PDF/A-4",
            "PDF/A-4e",
            "PDF/A-4f",
            "PDF/UA-1",
            "PDF/UA-2",
            "Factur-X",
        ),
        "pkg/modules/pdf/stages.go (pdfaProfiles, pdfuaProfiles, facturXProfile; a pair joins "
        "PDF/A-1 to PDF/A-3 or Factur-X with PDF/UA-1, PDF/A-4 with PDF/UA-2)",
        ("profile",),
    ),
    "FacturXLevel": Enumeration(
        ("MINIMUM", "BASIC WL", "BASIC", "EN 16931", "EXTENDED", "XRECHNUNG"),
        f"pkg/modules/pdf/stages.go (facturXLevels), from {LITHO} pkg/models/compliance.go",
        ("level",),
    ),
    "EncryptionAlgorithm": Enumeration(
        ("aes256", "aes128", "rc4-128", "rc4-40"),
        "pkg/modules/pdf/helpers.go (encryptAlgorithms)",
        ("algorithm",),
    ),
    "EncryptionPermission": Enumeration(
        (
            "print",
            "printHighQuality",
            "modifyContent",
            "extractText",
            "modifyAnnotations",
            "fillForms",
            "assemble",
        ),
        "pkg/modules/pdf/stage_types.go (permissionNames; each a boolean, true by default)",
        (),
        ("the keys of permissions",),
    ),
    "ColorTarget": Enumeration(
        ("cmyk", "rgb", "gray", "output-intent"),
        "pkg/modules/pdf/stage_types.go (convertColorsStage.validate)",
        ("target",),
    ),
    "StampPosition": Enumeration(
        (
            "center",
            "top-left",
            "top",
            "top-right",
            "left",
            "right",
            "bottom-left",
            "bottom",
            "bottom-right",
        ),
        f"pkg/modules/pdf/helpers.go (parsePosition), from {LITHO} pkg/pdf/stamp_position.go",
        ("position",),
    ),
    "StandardFont": Enumeration(
        (
            "Helvetica",
            "Helvetica-Bold",
            "Helvetica-Oblique",
            "Helvetica-BoldOblique",
            "Times-Roman",
            "Times-Bold",
            "Times-Italic",
            "Times-BoldItalic",
            "Courier",
            "Courier-Bold",
            "Courier-Oblique",
            "Courier-BoldOblique",
            "Symbol",
            "ZapfDingbats",
        ),
        "pkg/modules/pdf/helpers.go (stampFonts)",
        ("/forms/pdf/stamp-text:font",),
    ),
    "StampImageExtension": Enumeration(
        (".png", ".jpg", ".jpeg"),
        "pkg/modules/pdf/helpers.go (imageMimeType; matched in any case)",
        (),
        ("the extension of the file stamp-image names in image",),
    ),
    "AttachmentRelationship": Enumeration(
        ("Source", "Data", "Alternative", "Supplement", "Unspecified"),
        "pkg/modules/pdf/stage_types.go (attachStage.validate)",
        ("relationship",),
    ),
    "FileBookmarkLabel": Enumeration(
        ("title", "filename"),
        "pkg/modules/pdf/stage_types.go (labelSources)",
        (),
        ("the items of the label key of fileBookmarks",),
    ),
    "RenderFormat": Enumeration(
        ("png", "jpeg"),
        "pkg/modules/pdf/stage_types.go (renderStage.validate; quality is for jpeg only)",
        ("/forms/pdf/render:format",),
    ),
    "ExtractTextFormat": Enumeration(
        ("text", "markdown"),
        "pkg/modules/pdf/stage_types.go (extractTextStage.validate)",
        ("/forms/pdf/extract-text:format",),
    ),
    "WebhookMethod": Enumeration(
        ("POST", "PATCH", "PUT"),
        "pkg/modules/webhook/middleware.go (methodFromHeader)",
        (),
        ("the Gotenberg-Webhook-Method header",),
    ),
    "StageOperation": Enumeration(
        _STAGE_OPERATIONS,
        "pkg/modules/pdf/stages.go (stageFactories)",
        (),
        ("the op key of a stages item",),
    ),
}

JSON_TYPES: Final[dict[str, str]] = {
    "stages": "array<object>",
    "downloadFrom": "array<object>",
    "failOnHttpStatusCodes": "array<integer>",
    "failOnResourceHttpStatusCodes": "array<integer>",
    "ignoreResourceHttpStatusDomains": "array<string>",
    "ignoreResourceLoadingFailedDomains": "array<string>",
    "failOnConsoleMessageTypes": "array<string>",
    "cookies": "array<object>",
    "extraHttpHeaders": "object<string>",
    "emulatedMediaFeatures": "object<string>",
    "fileBookmarks": "object",
    "ranges": "array<string>",
    "placements": "array<object>",
    "bookmarks": "array<object>",
    "fields": "object",
    "regions": "array<object>",
    "permissions": "object<boolean>",
}
"""The JSON value each JSON-encoded form field holds, from the type Gotenberg decodes it into."""

STAGE_OPTIONS: Final[dict[str, tuple[str, ...]]] = {
    "merge": ("fileBookmarks", "dropSignatures"),
    "split": ("every", "ranges", "dropSignatures"),
    "select": ("pages", "dropSignatures"),
    "delete": ("pages", "dropSignatures"),
    "insert": ("source", "at", "sourcePages", "dropSignatures"),
    "rotate": ("angle", "pages"),
    "stamp-text": (
        "text",
        "pages",
        "x",
        "y",
        "position",
        "fontSize",
        "font",
        "color",
        "opacity",
        "rotation",
    ),
    "stamp-image": (
        "image",
        "pages",
        "x",
        "y",
        "position",
        "width",
        "height",
        "opacity",
        "rotation",
    ),
    "stamp-pdf": (
        "source",
        "sourcePage",
        "pages",
        "x",
        "y",
        "position",
        "scale",
        "opacity",
        "rotation",
    ),
    "compose": ("paperSize", "paperWidth", "paperHeight", "placements", "dropSignatures"),
    "set-metadata": (
        "title",
        "author",
        "subject",
        "keywords",
        "creator",
        "producer",
        "creationDate",
        "modDate",
    ),
    "clear-metadata": ("dropSignatures",),
    "set-bookmarks": ("bookmarks",),
    "set-form": ("fields",),
    "flatten-form": ("dropSignatures",),
    "flatten-transparency": ("dropSignatures",),
    "convert-colors": ("target", "dropSignatures"),
    "redact": ("regions", "dropSignatures"),
    "autotag": (),
    "attach": ("file", "name", "mimeType", "relationship"),
    "detach": ("name",),
    "optimize": (
        "objectStreams",
        "dedup",
        "recompressImages",
        "compressStreams",
        "subsetFonts",
        "dropSignatures",
    ),
    "encrypt": ("userPassword", "ownerPassword", "algorithm", "permissions", "dropSignatures"),
    "decrypt": ("password", "dropSignatures"),
    "remediate": (
        "profile",
        "language",
        "aggressive",
        "figureAltText",
        "xml",
        "level",
        "documentType",
        "dropSignatures",
    ),
    "sign": (
        "certificate",
        "key",
        "certificatePassword",
        "reason",
        "location",
        "contactInfo",
        "name",
        "pades",
        "timestampUrl",
    ),
    "timestamp": ("timestampUrl",),
    "render": ("pages", "dpi", "format", "quality"),
    "extract-attachments": ("name",),
    "extract-text": ("pages", "format", "invisible", "artifacts", "annotations"),
}
"""Each stage's options, the JSON tags of its type in pkg/modules/pdf/stage_types.go."""

STAGE_FILE_OPTIONS: Final[dict[str, tuple[str, ...]]] = {
    "insert": ("source",),
    "stamp-image": ("image",),
    "stamp-pdf": ("source",),
    "attach": ("file",),
    "remediate": ("xml",),
    "sign": ("certificate", "key"),
}
"""The options naming an uploaded file the stage reads (the stages' files() methods)."""

LAST_STAGES: Final = ("render", "extract-attachments", "extract-text")
"""The stages that read the final documents and must come last (stages.go readsFinal)."""

ONCE_STAGES: Final = ("remediate", "encrypt", "sign", "timestamp")
"""The stages a list may hold once (stages.go validatePositions); decrypt must come first."""
