"""The stage signing each PDF."""

from __future__ import annotations

from dataclasses import KW_ONLY, dataclass, field
from typing import TYPE_CHECKING, ClassVar, final

from xtr_http_client_contracts import MultipartFile

from xtr_gotenberg.enumeration import StageOperation

from ._file_reference import file_reference
from ._option_checks import check_http_url
from ._stage_json import stage_json

if TYPE_CHECKING:
    from xtr_gotenberg.value_object import JsonValue

__all__ = ["SignStage"]


@final
@dataclass(frozen=True, slots=True)
class SignStage:
    """Sign each PDF with an uploaded PKCS#12 file, or a PEM certificate and its key.

    The certificate password stays out of the stage's ``repr``, so a log or a trace showing
    the stage never shows it.
    """

    operation: ClassVar[StageOperation] = StageOperation.SIGN

    certificate: MultipartFile
    """A PKCS#12 file, or a PEM certificate given with its ``key``."""

    _: KW_ONLY

    key: MultipartFile | None = None
    """The PEM private key of a PEM ``certificate``."""

    certificate_password: str | None = field(default=None, repr=False)
    """Opens the PKCS#12 file."""

    reason: str | None = None
    location: str | None = None
    contact_info: str | None = None
    name: str | None = None
    """The signer's name."""

    pades: bool | None = None
    """Signs as PAdES, the profile European electronic signatures follow."""

    timestamp_url: str | None = None
    """An RFC 3161 timestamp authority whose timestamp the signature embeds."""

    def __post_init__(self) -> None:
        """Refuse what Gotenberg refuses: files it cannot find, an authority it cannot reach.

        Raises:
            InvalidBuilderConfigurationError: When a file has no name left once sanitized, or
                ``timestamp_url`` is not an absolute ``http`` or ``https`` URL.
        """
        for upload in self.files():
            _ = file_reference(upload)
        check_http_url(self.operation, "timestamp_url", self.timestamp_url)

    def to_json(self) -> dict[str, JsonValue]:
        """Return the item of ``stages`` signing the PDFs, naming the files as uploaded."""
        return stage_json(
            self.operation,
            {
                "certificate": file_reference(self.certificate),
                "key": None if self.key is None else file_reference(self.key),
                "certificatePassword": self.certificate_password,
                "reason": self.reason,
                "location": self.location,
                "contactInfo": self.contact_info,
                "name": self.name,
                "pades": self.pades,
                "timestampUrl": self.timestamp_url,
            },
        )

    def files(self) -> tuple[MultipartFile, ...]:
        """Return the certificate, and its key when given, which the request uploads."""
        return (self.certificate,) if self.key is None else (self.certificate, self.key)
