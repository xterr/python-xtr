"""The stage repairing each PDF to a conformance profile."""

from __future__ import annotations

from dataclasses import KW_ONLY, dataclass
from typing import TYPE_CHECKING, ClassVar, Final, assert_never, final

from xtr_http_client_contracts import MultipartFile

from xtr_gotenberg.enumeration import FacturXLevel, RemediationProfile, StageOperation
from xtr_gotenberg.exception import InvalidBuilderConfigurationError, MissingRequiredFieldError

from ._file_reference import file_reference
from ._stage_json import stage_json

if TYPE_CHECKING:
    from collections.abc import Mapping

    from xtr_gotenberg.value_object import JsonValue

__all__ = ["RemediateStage"]

_PAIRED_PDFUA: Final[Mapping[RemediationProfile, RemediationProfile]] = {
    **dict.fromkeys(
        (
            RemediationProfile.PDF_A_1A,
            RemediationProfile.PDF_A_1B,
            RemediationProfile.PDF_A_2A,
            RemediationProfile.PDF_A_2B,
            RemediationProfile.PDF_A_2U,
            RemediationProfile.PDF_A_3A,
            RemediationProfile.PDF_A_3B,
            RemediationProfile.PDF_A_3U,
            RemediationProfile.FACTUR_X,
        ),
        RemediationProfile.PDF_UA_1,
    ),
    **dict.fromkeys(
        (RemediationProfile.PDF_A_4, RemediationProfile.PDF_A_4E, RemediationProfile.PDF_A_4F),
        RemediationProfile.PDF_UA_2,
    ),
}
"""The PDF/UA profile each PDF/A profile pairs with: the one built on the same PDF version.

PDF/UA-1 builds on PDF 1.x, as PDF/A-1 to PDF/A-3 and Factur-X do; PDF/UA-2 and PDF/A-4 on
PDF 2.0.
"""


@final
@dataclass(frozen=True, slots=True)
class RemediateStage:
    """Repair each PDF to a conformance profile — PDF/A, PDF/UA, or a Factur-X invoice.

    Factur-X embeds the invoice's XML data, given as ``xml``, at its ``level``; without
    ``xml``, it repairs the invoice the PDF already carries.
    """

    operation: ClassVar[StageOperation] = StageOperation.REMEDIATE

    profile: RemediationProfile | tuple[RemediationProfile, RemediationProfile]
    """One profile, or a PDF/A profile, or Factur-X, paired with the PDF/UA profile of its PDF
    version, in either order: the PDF then conforms to both."""

    _: KW_ONLY

    language: str | None = None
    """The language of the text, such as ``"fr"``; English when left out."""

    aggressive: bool | None = None
    """Allows the fixes that may change how pages look."""

    figure_alt_text: str | None = None
    """The alternate text given to each figure lacking one."""

    xml: MultipartFile | None = None
    """The Factur-X invoice XML to embed, uploaded with the stage."""

    level: FacturXLevel | None = None
    """The Factur-X level the XML is written at; needed with ``xml``."""

    document_type: str | None = None
    """The Factur-X document type; ``"INVOICE"`` when left out."""

    drop_signatures: bool | None = None
    """Lets a signed PDF be repaired: no signature survives a new file, so each is dropped."""

    def __post_init__(self) -> None:
        """Refuse what Gotenberg refuses: a pair it cannot conform to, misplaced invoice options.

        Raises:
            InvalidBuilderConfigurationError: When the pair is not a PDF/A profile, or
                Factur-X, with the PDF/UA profile of its PDF version; when ``xml``, ``level``
                or ``document_type`` is given to a profile other than Factur-X; when
                ``level`` or ``document_type`` is given without ``xml``; or when ``xml`` has
                no name left once sanitized.
            MissingRequiredFieldError: When ``xml`` is given without its ``level``.
        """
        profiles = self._profiles()
        if len(profiles) > 1 and not _is_pair(*profiles):
            raise InvalidBuilderConfigurationError(
                "The remediate stage's profile pair must join a PDF/A profile, or Factur-X, "
                f"with the PDF/UA profile of its PDF version, got {', '.join(profiles)}"
            )
        invoice_options = self.xml is not None or self.level is not None or bool(self.document_type)
        if invoice_options and RemediationProfile.FACTUR_X not in profiles:
            raise InvalidBuilderConfigurationError(
                "The remediate stage's xml, level and document_type only apply to the "
                "Factur-X profile"
            )
        if self.xml is None:
            if invoice_options:
                raise InvalidBuilderConfigurationError(
                    "The remediate stage's level and document_type need xml, the Factur-X "
                    "invoice XML to embed; without it, the invoice the PDF carries is repaired"
                )
            return
        _ = file_reference(self.xml)
        if self.level is None:
            raise MissingRequiredFieldError(
                "The remediate stage needs the level the Factur-X xml is written at"
            )

    def to_json(self) -> dict[str, JsonValue]:
        """Return the item of ``stages`` repairing the PDFs, naming the XML as uploaded."""
        profiles: list[JsonValue] = [profile.value for profile in self._profiles()]
        return stage_json(
            self.operation,
            {
                "profile": profiles[0] if len(profiles) == 1 else profiles,
                "language": self.language,
                "aggressive": self.aggressive,
                "figureAltText": self.figure_alt_text,
                "xml": None if self.xml is None else file_reference(self.xml),
                "level": self.level,
                "documentType": self.document_type,
                "dropSignatures": self.drop_signatures,
            },
        )

    def files(self) -> tuple[MultipartFile, ...]:
        """Return the invoice XML when given, which the request uploads for the stage."""
        return () if self.xml is None else (self.xml,)

    def _profiles(self) -> tuple[RemediationProfile, ...]:
        match self.profile:
            case RemediationProfile():
                return (self.profile,)
            case tuple():
                return self.profile
            case _:  # pragma: no cover -- exhaustive over one profile or a pair
                assert_never(self.profile)


def _is_pair(first: RemediationProfile, second: RemediationProfile) -> bool:
    return _PAIRED_PDFUA.get(first) == second or _PAIRED_PDFUA.get(second) == first
