"""The stage removing the encryption of each PDF."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING, ClassVar, final

from xtr_gotenberg.enumeration import StageOperation

from ._stage_json import stage_json

if TYPE_CHECKING:
    from xtr_http_client_contracts import MultipartFile

    from xtr_gotenberg.value_object import JsonValue

__all__ = ["DecryptStage"]


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class DecryptStage:
    """Open each encrypted PDF with its password and remove the encryption.

    Gotenberg runs it only as the first stage, before anything reads the PDFs. The password
    stays out of the stage's ``repr``, so a log or a trace showing the stage never shows it.
    """

    operation: ClassVar[StageOperation] = StageOperation.DECRYPT

    password: str | None = field(default=None, repr=False)
    """The user or the owner password."""

    drop_signatures: bool | None = None
    """Lets a signed PDF be decrypted: no signature survives a new file, so each is dropped."""

    def to_json(self) -> dict[str, JsonValue]:
        """Return the item of ``stages`` decrypting the PDFs."""
        return stage_json(
            self.operation, {"password": self.password, "dropSignatures": self.drop_signatures}
        )

    def files(self) -> tuple[MultipartFile, ...]:
        """Return no file: the password travels in the stage itself."""
        return ()
