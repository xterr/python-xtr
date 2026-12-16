"""A file Gotenberg downloads, as if it had been uploaded."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import KW_ONLY, dataclass, field
from typing import TYPE_CHECKING, final

from xtr_gotenberg.exception import InvalidBuilderConfigurationError

if TYPE_CHECKING:
    from .json_value import JsonValue

__all__ = ["DownloadFrom"]


@final
@dataclass(frozen=True, slots=True)
class DownloadFrom:
    """A file Gotenberg downloads before the route runs, as if it had been uploaded.

    The file goes from where it is stored to Gotenberg directly, so the application never
    carries its bytes.
    """

    url: str
    _: KW_ONLY
    extra_http_headers: Mapping[str, str] = field(default_factory=dict[str, str], repr=False)
    """Headers Gotenberg sends with the download — the credential the URL needs, say, so kept
    out of the ``repr``."""

    filename: str | None = None
    """The name the file takes, over the one the download answers with."""

    def __post_init__(self) -> None:
        """Refuse what Gotenberg refuses: a blank URL, or a filename holding no name."""
        if not self.url.strip():
            raise InvalidBuilderConfigurationError("A download needs the URL of the file")
        if self.filename is not None and not self.filename.strip():
            raise InvalidBuilderConfigurationError(
                "A download's filename must hold a name, such as 'file.pdf', or be left out"
            )

    def to_json(self) -> dict[str, JsonValue]:
        """Return the item of the ``downloadFrom`` form field downloading this file."""
        item: dict[str, JsonValue] = {
            "url": self.url,
            "extraHttpHeaders": {**self.extra_http_headers},
        }
        if self.filename is not None:
            item["filename"] = self.filename
        return item
