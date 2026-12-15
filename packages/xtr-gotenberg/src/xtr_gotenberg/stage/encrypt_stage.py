"""The stage protecting each PDF with passwords."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING, ClassVar, final

from xtr_gotenberg.enumeration import EncryptionAlgorithm, StageOperation
from xtr_gotenberg.exception import MissingRequiredFieldError
from xtr_gotenberg.value_object import EncryptionPermissions

from ._stage_json import stage_json

if TYPE_CHECKING:
    from xtr_http_client_contracts import MultipartFile

    from xtr_gotenberg.value_object import JsonValue

__all__ = ["EncryptStage"]


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class EncryptStage:
    """Encrypt each PDF, protecting it with a user password, an owner password, or both.

    The passwords stay out of the stage's ``repr``, so a log or a trace showing the stage
    never shows them.
    """

    operation: ClassVar[StageOperation] = StageOperation.ENCRYPT

    user_password: str | None = field(default=None, repr=False)
    """Needed to open the PDF."""

    owner_password: str | None = field(default=None, repr=False)
    """Needed to do what ``permissions`` denies."""

    algorithm: EncryptionAlgorithm | None = None
    """AES-256 when left out."""

    permissions: EncryptionPermissions | None = None
    """What a reader without the owner password may do; everything when left out."""

    drop_signatures: bool | None = None
    """Lets a signed PDF be encrypted: no signature survives a new file, so each is dropped."""

    def __post_init__(self) -> None:
        """Refuse an encryption without a password, which Gotenberg answers with a 400.

        Raises:
            MissingRequiredFieldError: When neither password is given, or both are empty.
        """
        if not self.user_password and not self.owner_password:
            raise MissingRequiredFieldError(
                "The encrypt stage needs a password: user_password, owner_password, or both"
            )

    def to_json(self) -> dict[str, JsonValue]:
        """Return the item of ``stages`` encrypting the PDFs."""
        permissions = None if self.permissions is None else self.permissions.to_json()
        return stage_json(
            self.operation,
            {
                "userPassword": self.user_password,
                "ownerPassword": self.owner_password,
                "algorithm": self.algorithm,
                "permissions": permissions,
                "dropSignatures": self.drop_signatures,
            },
        )

    def files(self) -> tuple[MultipartFile, ...]:
        """Return no file: the passwords travel in the stage itself."""
        return ()
