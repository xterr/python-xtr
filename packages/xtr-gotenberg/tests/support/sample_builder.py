"""A builder small enough to read whole, for the tests of what every builder shares.

It declares what a real builder declares — defaults an application may configure, a field
written as JSON, files, a header written as JSON — on a route of its own, and hands back each
answer with what it would have built a result from.
"""

from __future__ import annotations

from abc import ABC
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import TYPE_CHECKING, Self, final, override

from xtr_http_client_contracts import HttpResponseInterface, MultipartFile

from tests.support.recording_client import RecordingClient
from xtr_gotenberg.builder import AbstractBuilder, BuilderInterface
from xtr_gotenberg.decorator import configuration_node, normalize_headers, normalize_payload
from xtr_gotenberg.enumeration import Disposition, Unit
from xtr_gotenberg.processor import ProcessorInterface
from xtr_gotenberg.value_object import Cookie
from xtr_gotenberg.version import CheckedVersionFetcher, StaticVersionFetcher, version_policy

if TYPE_CHECKING:
    from collections.abc import Iterator

    from xtr_gotenberg.client import GotenbergClientInterface
    from xtr_gotenberg.version import VersionFetcherInterface

__all__ = [
    "EXTRA_HEADERS",
    "WEBHOOK_EVENTS_URL",
    "WEBHOOK_URL",
    "PaperBehavior",
    "SampleAccepted",
    "SampleBuilder",
    "SampleFile",
    "sample_builder",
    "to_webhook",
]

EXTRA_HEADERS = "Gotenberg-Webhook-Extra-Http-Headers"
WEBHOOK_URL = "Gotenberg-Webhook-Url"
WEBHOOK_EVENTS_URL = "Gotenberg-Webhook-Events-Url"


@final
@dataclass(frozen=True, slots=True)
class SampleFile:
    """What the sample makes of the answer to ``generate()``."""

    response: HttpResponseInterface
    processor: ProcessorInterface[object] | None
    disposition: Disposition


@final
@dataclass(frozen=True, slots=True)
class SampleAccepted:
    """What the sample makes of the answer to ``generate_async()``."""

    response: HttpResponseInterface


class PaperBehavior(BuilderInterface, ABC):
    """Options several builders would share, declared apart from them as a mixin."""

    @configuration_node
    def paper_width(self, width: float | str) -> Self:
        number, unit = Unit.parse(width)
        self.get_body_bag().set("paperWidth", f"{number:g}{unit}")
        return self

    @configuration_node
    def landscape(self, landscape: bool = True) -> Self:
        self.get_body_bag().set("landscape", landscape)
        return self


class SampleBuilder(PaperBehavior, AbstractBuilder[SampleFile, SampleAccepted]):
    """Sends to ``forms/sample``."""

    @configuration_node
    def cookies(self, cookies: Sequence[Cookie]) -> Self:
        self.get_body_bag().set("cookies", list(cookies))
        return self

    @configuration_node
    def files(self, *files: MultipartFile) -> Self:
        self.get_body_bag().set("files", files)
        return self

    def webhook_extra_headers(self, headers: Mapping[str, str]) -> Self:
        self.get_headers_bag().set(EXTRA_HEADERS, headers)
        return self

    @property
    @override
    def _endpoint(self) -> str:
        return "forms/sample"

    @normalize_payload("cookies")
    def _normalize_cookies(
        self, field: str, cookies: Sequence[Cookie]
    ) -> Iterator[tuple[str, object]]:
        yield field, [cookie.to_json() for cookie in cookies]

    @normalize_payload("files")
    def _normalize_files(
        self, field: str, files: Sequence[MultipartFile]
    ) -> Iterator[tuple[str, object]]:
        for file in files:
            yield field, file

    @normalize_headers(EXTRA_HEADERS)
    def _normalize_extra_headers(
        self, name: str, headers: Mapping[str, str]
    ) -> Iterator[tuple[str, object]]:
        yield name, dict(sorted(headers.items()))

    @override
    def _file_result(self, response: HttpResponseInterface) -> SampleFile:
        return SampleFile(response, self._processor, self._disposition)

    @override
    def _async_result(self, response: HttpResponseInterface) -> SampleAccepted:
        return SampleAccepted(response)


def to_webhook[BuilderT: BuilderInterface](builder: BuilderT) -> BuilderT:
    """Name a webhook on ``builder`` the way the webhook behaviour does: with both its URLs."""
    builder.get_headers_bag().set(WEBHOOK_URL, "https://hooks.example.com/file")
    builder.get_headers_bag().set(WEBHOOK_EVENTS_URL, "https://hooks.example.com/events")
    return builder


def sample_builder(
    client: GotenbergClientInterface | None = None,
    version_fetcher: VersionFetcherInterface | None = None,
) -> SampleBuilder:
    """A sample builder talking to a recording client and a server at the pinned release."""
    return SampleBuilder(
        RecordingClient() if client is None else client,
        CheckedVersionFetcher(
            StaticVersionFetcher(version_policy.PINNED)
            if version_fetcher is None
            else version_fetcher
        ),
    )
