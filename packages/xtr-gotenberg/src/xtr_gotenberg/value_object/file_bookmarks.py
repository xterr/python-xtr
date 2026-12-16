"""How a merge labels the bookmark it adds for each PDF."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, final

from xtr_gotenberg.enumeration import FileBookmarkLabel
from xtr_gotenberg.exception import InvalidBuilderConfigurationError

if TYPE_CHECKING:
    from .json_value import JsonValue

__all__ = ["FileBookmarks"]


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class FileBookmarks:
    """How a merge labels the bookmark it adds for each PDF, at its first page.

    Each PDF's own bookmarks are nested under it, so the merged outline keeps every one. Left to
    its defaults, a PDF is labelled by its title, or by its filename when it has none.
    """

    label: tuple[FileBookmarkLabel, ...] = ()
    """The sources to try, in order; the filename always comes last."""

    labels: Mapping[str, str] = field(default_factory=dict[str, str])
    """The label of the PDFs it names, by filename, over what ``label`` would give."""

    def __post_init__(self) -> None:
        """Refuse what Gotenberg refuses: a blank label given to a file."""
        blank = sorted(name for name, text in self.labels.items() if not text.strip())
        if blank:
            raise InvalidBuilderConfigurationError(
                f"A file bookmark label must not be blank; blank for {', '.join(map(repr, blank))}"
            )

    def to_json(self) -> dict[str, JsonValue]:
        """Return the ``fileBookmarks`` form field, holding only what was given."""
        item: dict[str, JsonValue] = {}
        if self.label:
            item["label"] = [source.value for source in self.label]
        if self.labels:
            item["labels"] = {**self.labels}
        return item
