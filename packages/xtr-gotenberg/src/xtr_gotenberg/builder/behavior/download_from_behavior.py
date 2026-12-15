"""The files Gotenberg downloads itself, as if they had been uploaded."""

from __future__ import annotations

from abc import ABC
from typing import TYPE_CHECKING, Final, Self

from xtr_gotenberg.builder.builder_interface import BuilderInterface
from xtr_gotenberg.decorator import configuration_node, normalize_payload
from xtr_gotenberg.value_object import DownloadFrom

if TYPE_CHECKING:
    from collections.abc import Iterator

__all__ = ["DownloadFromBehavior"]

_DOWNLOAD_FROM: Final = "downloadFrom"


class DownloadFromBehavior(BuilderInterface, ABC):
    """Files Gotenberg downloads before the route runs, sent as the ``downloadFrom`` JSON array.

    A downloaded file goes from where it is stored to Gotenberg directly — the application
    never carries its bytes — and counts as a file uploaded under ``files``.
    """

    @configuration_node
    def download_from(self, *downloads: DownloadFrom) -> Self:
        """Give the files Gotenberg downloads, in place of any given before.

        Args:
            *downloads: Each file's URL, and the headers and name Gotenberg downloads it
                with. None at all leaves the field out, as Gotenberg refuses it empty.

        Returns:
            This builder.
        """
        if downloads:
            self.get_body_bag().set(_DOWNLOAD_FROM, downloads)
        else:
            self.get_body_bag().unset(_DOWNLOAD_FROM)
        return self

    @normalize_payload(_DOWNLOAD_FROM)
    def _normalize_download_from(
        self, field: str, downloads: tuple[DownloadFrom, ...]
    ) -> Iterator[tuple[str, object]]:
        """Send the downloads as one JSON array, each as the entry Gotenberg reads."""
        yield field, [download.to_json() for download in downloads]
