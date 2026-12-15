"""The builder running a list of PDF operations, one after the other, on the PDFs it is given."""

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
from xtr_gotenberg.exception import MissingRequiredFieldError

if TYPE_CHECKING:
    from xtr_logging_contracts import LoggerInterface

    from xtr_gotenberg.client import GotenbergClientInterface
    from xtr_gotenberg.version import CheckedVersionFetcher
    from xtr_gotenberg.webhook import WebhookConfigurationRegistryInterface

__all__ = ["PipePdfBuilder"]

_STAGES: Final = "stages"
_PDF: Final = frozenset({".pdf"})


@final
class PipePdfBuilder(
    FilesBehavior,
    StagesBehavior,
    ArchivesBehavior,
    DownloadFromBehavior,
    WebhookBehavior,
    AbstractFileBuilder,
):
    """Runs the stages it is given, in order, on PDFs: one request for a whole pipeline.

    Sends to ``forms/pdf/pipe``. Each stage works on what the one before it made, so the
    answer is what the last one made — a PDF, an image, text, or a ZIP archive when more than
    one file is left. Which stage may follow which is Gotenberg's to check: a pipeline it
    cannot run is answered with a 400 naming the stage.

    The PDFs are given with :meth:`files`, inside an archive, or as a download. A file a stage
    reads, such as a picture to stamp, goes with the stage, whatever its extension, and is
    left out of the PDFs worked on.
    """

    def __init__(
        self,
        client: GotenbergClientInterface,
        version_fetcher: CheckedVersionFetcher,
        webhook_configuration_registry: WebhookConfigurationRegistryInterface,
        logger: LoggerInterface | None = None,
    ) -> None:
        """Start with no PDF and no stage.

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
        """The route running a list of stages."""
        return "forms/pdf/pipe"

    @property
    @override
    def _allowed_file_extensions(self) -> frozenset[str]:
        """The route works on PDFs only."""
        return _PDF

    @property
    @override
    def _webhook_configuration_registry(self) -> WebhookConfigurationRegistryInterface:
        """The webhooks the application configured, by name."""
        return self._webhook_registry

    @override
    def _validate(self) -> None:
        """Refuse a request with no PDF to work on, or no stage to run on them.

        Raises:
            MissingRequiredFieldError: When no PDF is given in any way, or no stage is.
        """
        self._require_files()
        if self.get_body_bag().get(_STAGES) is None:
            raise MissingRequiredFieldError(
                "The forms/pdf/pipe route needs stages(): the operations to run on the PDFs, "
                "in order"
            )
