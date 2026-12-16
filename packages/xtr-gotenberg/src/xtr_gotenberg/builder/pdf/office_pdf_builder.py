"""The builder converting office documents to PDF through LibreOffice."""

from __future__ import annotations

from typing import TYPE_CHECKING, Final, final, override

from xtr_gotenberg.builder.abstract_file_builder import AbstractFileBuilder
from xtr_gotenberg.builder.behavior import (
    ArchivesBehavior,
    DownloadFromBehavior,
    FilesBehavior,
    StagesBehavior,
    WebhookBehavior,
)
from xtr_gotenberg.builder.behavior.office import (
    ExportBehavior,
    ImagesBehavior,
    NativePdfFormatsBehavior,
    NativeWatermarkBehavior,
    PagePropertiesBehavior,
    ViewerPreferencesBehavior,
)
from xtr_gotenberg.enumeration import LibreOfficeExtension

if TYPE_CHECKING:
    from xtr_logging_contracts import LoggerInterface

    from xtr_gotenberg.client import GotenbergClientInterface
    from xtr_gotenberg.version import CheckedVersionFetcher
    from xtr_gotenberg.webhook import WebhookConfigurationRegistryInterface

__all__ = ["OfficePdfBuilder"]

_EXTENSIONS: Final[frozenset[str]] = frozenset(LibreOfficeExtension)


@final
class OfficePdfBuilder(
    FilesBehavior,
    StagesBehavior,
    ArchivesBehavior,
    DownloadFromBehavior,
    WebhookBehavior,
    PagePropertiesBehavior,
    ExportBehavior,
    ImagesBehavior,
    NativeWatermarkBehavior,
    NativePdfFormatsBehavior,
    ViewerPreferencesBehavior,
    AbstractFileBuilder,
):
    """Convert office documents — Word, Excel, PowerPoint, OpenDocument and more — to PDF.

    LibreOffice converts each document to a PDF of its own, named after it: ``report.docx``
    gives ``report.docx.pdf``. The stages then run on those PDFs — a merge stage joins them
    into one — and Gotenberg answers with a ZIP archive when more than one is left.

    A document is given with :meth:`files`, inside an archive, or as a download, and has an
    extension of :class:`~xtr_gotenberg.enumeration.LibreOfficeExtension`, in any case. A
    file a stage reads, such as a picture to stamp, is no document to convert, whatever its
    extension: it goes with the stage.
    """

    def __init__(
        self,
        client: GotenbergClientInterface,
        version_fetcher: CheckedVersionFetcher,
        webhook_configuration_registry: WebhookConfigurationRegistryInterface,
        logger: LoggerInterface | None = None,
    ) -> None:
        """Start with no document to convert.

        Args:
            client: What sends the request.
            version_fetcher: Says which release the server runs, refusing one this library
                cannot talk to; shared by every builder.
            webhook_configuration_registry: The webhooks the application configured, which
                :meth:`webhook_configuration` names.
            logger: Where the builder's behaviours report what they leave out. ``None``
                reports nothing.
        """
        super().__init__(client, version_fetcher, logger)
        self._webhook_registry: WebhookConfigurationRegistryInterface = (
            webhook_configuration_registry
        )

    @property
    @override
    def _endpoint(self) -> str:
        """The LibreOffice conversion route."""
        return "forms/libreoffice/convert"

    @property
    @override
    def _allowed_file_extensions(self) -> frozenset[str]:
        """Every extension LibreOffice converts."""
        return _EXTENSIONS

    @property
    @override
    def _webhook_configuration_registry(self) -> WebhookConfigurationRegistryInterface:
        """The webhooks the application configured, by name."""
        return self._webhook_registry

    @override
    def _validate(self) -> None:
        """Refuse a request with no document, or options Gotenberg refuses together.

        Raises:
            MissingRequiredFieldError: When no document is given in any way, or a side of
                the paper is given without the other and without a paper size.
            InvalidBuilderConfigurationError: When both watermarks are asked for, or PDF/A-4
                with PDF/UA.
        """
        self._require_files()
        self._check_paper_sides()
        self._check_single_watermark()
        self._check_native_pdf_formats()
