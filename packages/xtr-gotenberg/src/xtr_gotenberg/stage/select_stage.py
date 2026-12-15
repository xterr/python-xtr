"""The stage keeping some pages of each PDF."""

from __future__ import annotations

from dataclasses import KW_ONLY, dataclass
from typing import TYPE_CHECKING, ClassVar, final

from xtr_gotenberg.enumeration import StageOperation

from ._option_checks import check_pages
from ._stage_json import stage_json

if TYPE_CHECKING:
    from xtr_http_client_contracts import MultipartFile

    from xtr_gotenberg.value_object import JsonValue

__all__ = ["SelectStage"]


@final
@dataclass(frozen=True, slots=True)
class SelectStage:
    """Keep the given pages of each PDF, in the order given, and drop the others."""

    operation: ClassVar[StageOperation] = StageOperation.SELECT

    pages: str
    """The pages to keep, such as ``"3,1-2"``, ``"odd"`` or ``"last"``."""

    _: KW_ONLY

    drop_signatures: bool | None = None
    """Lets a signed PDF be cut: no signature survives a new file, so each is dropped."""

    def __post_init__(self) -> None:
        """Refuse blank pages, which Gotenberg answers with a 400.

        Raises:
            MissingRequiredFieldError: When ``pages`` is blank.
        """
        check_pages(self.operation, self.pages)

    def to_json(self) -> dict[str, JsonValue]:
        """Return the item of ``stages`` keeping the pages."""
        return stage_json(
            self.operation, {"pages": self.pages, "dropSignatures": self.drop_signatures}
        )

    def files(self) -> tuple[MultipartFile, ...]:
        """Return no file: a selection reads only the PDFs it cuts."""
        return ()
