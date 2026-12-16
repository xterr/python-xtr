"""A builder made of every shared behaviour, for the tests of those behaviours.

It sends to the pipe route, which reads every field the shared behaviours write — files,
archives, downloads, stages — and takes a webhook, so its requests can be checked against
the pinned field table as a real builder's are.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Final, final, override

from tests.support.recording_client import RecordingClient
from xtr_gotenberg.builder import AbstractFileBuilder
from xtr_gotenberg.builder.behavior import (
    ArchivesBehavior,
    DownloadFromBehavior,
    FilesBehavior,
    StagesBehavior,
    WebhookBehavior,
)
from xtr_gotenberg.enumeration import HttpMethod
from xtr_gotenberg.exception import MissingRequiredFieldError
from xtr_gotenberg.version import CheckedVersionFetcher, StaticVersionFetcher, version_policy
from xtr_gotenberg.webhook import WebhookConfiguration, WebhookConfigurationRegistry

if TYPE_CHECKING:
    from xtr_gotenberg.client import GotenbergClientInterface
    from xtr_gotenberg.webhook import WebhookConfigurationRegistryInterface

__all__ = ["BILLING", "BehaviorBuilder", "behavior_builder"]

BILLING: Final = WebhookConfiguration(
    "https://billing.example.com/file",
    "https://billing.example.com/events",
    method=HttpMethod.PUT,
    extra_http_headers={"Authorization": "Bearer s3cret"},
)
"""The webhook :func:`behavior_builder` knows as ``billing``."""


@final
class BehaviorBuilder(
    FilesBehavior,
    StagesBehavior,
    ArchivesBehavior,
    DownloadFromBehavior,
    WebhookBehavior,
    AbstractFileBuilder,
):
    """Sends to ``forms/pdf/pipe``: PDFs, and the stages run on them."""

    def __init__(
        self,
        client: GotenbergClientInterface,
        version_fetcher: CheckedVersionFetcher,
        webhook_configuration_registry: WebhookConfigurationRegistryInterface,
    ) -> None:
        super().__init__(client, version_fetcher)
        self._registry: WebhookConfigurationRegistryInterface = webhook_configuration_registry

    @property
    @override
    def _endpoint(self) -> str:
        return "forms/pdf/pipe"

    @property
    @override
    def _allowed_file_extensions(self) -> frozenset[str]:
        return frozenset({".pdf"})

    @property
    @override
    def _webhook_configuration_registry(self) -> WebhookConfigurationRegistryInterface:
        return self._registry

    @override
    def _validate(self) -> None:
        self._require_files()
        if self.get_body_bag().get("stages") is None:
            raise MissingRequiredFieldError("The pipe route needs a stage to run")


def behavior_builder(client: GotenbergClientInterface | None = None) -> BehaviorBuilder:
    """A builder talking to a recording client, a server at the pinned release, and knowing
    one webhook, ``billing``."""
    return BehaviorBuilder(
        RecordingClient() if client is None else client,
        CheckedVersionFetcher(StaticVersionFetcher(version_policy.PINNED)),
        WebhookConfigurationRegistry({"billing": BILLING}),
    )
