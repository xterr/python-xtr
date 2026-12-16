"""The builder repairing each PDF to a conformance profile."""

from __future__ import annotations

from typing import TYPE_CHECKING, Self, final

from xtr_gotenberg.builder.behavior._upload import upload
from xtr_gotenberg.decorator import configuration_node
from xtr_gotenberg.enumeration import RemediationProfile
from xtr_gotenberg.exception import InvalidBuilderConfigurationError
from xtr_gotenberg.stage import RemediateStage

from ._stage_options import StageOptionsBuilder

if TYPE_CHECKING:
    from xtr_gotenberg.builder.behavior._upload import FileSource
    from xtr_gotenberg.enumeration import FacturXLevel

__all__ = ["RemediatePdfBuilder"]


@final
class RemediatePdfBuilder(StageOptionsBuilder, stage=RemediateStage):
    """Repairs each PDF to a conformance profile — PDF/A, PDF/UA, or a Factur-X invoice.

    Sends to ``forms/pdf/remediate``, the options of
    :class:`~xtr_gotenberg.stage.RemediateStage`. The XML a Factur-X invoice embeds, given to
    :meth:`xml`, is uploaded with the PDFs and only read from.

    How to repair may be configured for every PDF. The invoice options — :meth:`xml`,
    :meth:`level`, :meth:`document_type` — may not: they describe one invoice, and hold for
    Factur-X alone, so a configured one would have every other repair refused.
    """

    @configuration_node
    def profile(self, *profiles: RemediationProfile) -> Self:
        """Say which profile each PDF is repaired to conform to.

        Args:
            *profiles: One profile; or a PDF/A profile, or Factur-X, with the PDF/UA profile
                of its PDF version — PDF/UA-1 with PDF/A-1 to PDF/A-3 and Factur-X, PDF/UA-2
                with PDF/A-4 — in either order, for the PDF to conform to both. None at all
                unsets the profile.

        Returns:
            This builder.

        Raises:
            InvalidBuilderConfigurationError: When more than two profiles are given.
        """
        match profiles:
            case ():
                return self._set_stage_option("profile", None)
            case (single,):
                return self._set_stage_option("profile", single)
            case (_, _):
                return self._set_stage_option("profile", profiles)
            case _:
                raise InvalidBuilderConfigurationError(
                    "A PDF is repaired to one profile, or to a pair of them, got "
                    f"{len(profiles)}: {', '.join(profiles)}"
                )

    @configuration_node
    def language(self, language: str) -> Self:
        """Say which language the text is in; English by default.

        Args:
            language: A language tag, such as ``"fr"``.

        Returns:
            This builder.
        """
        return self._set_stage_option("language", language)

    @configuration_node
    def aggressive(self, aggressive: bool = True) -> Self:
        """Allow the fixes that may change how pages look.

        Args:
            aggressive: Whether they are allowed.

        Returns:
            This builder.
        """
        return self._set_stage_option("aggressive", aggressive)

    @configuration_node
    def figure_alt_text(self, text: str) -> Self:
        """Give the alternate text each figure lacking one is given.

        Args:
            text: The text, such as ``"Figure"``.

        Returns:
            This builder.
        """
        return self._set_stage_option("figure_alt_text", text)

    def xml(self, xml: FileSource) -> Self:
        """Give the Factur-X invoice XML to embed; without it, the PDF's own is repaired.

        It is named, uploaded and found by Gotenberg under its last segment, its control
        characters dropped, composed to NFC; the PDFs to work on are sorted around it.

        Args:
            xml: A path, a :class:`~xtr_http_client_contracts.MultipartFile`, or a name with
                its bytes.

        Returns:
            This builder.

        Raises:
            InvalidBuilderConfigurationError: When it is none of these kinds, a path names no
                file, or the file has no name left once sanitized.
        """
        return self._set_stage_option("xml", upload(xml))

    def level(self, level: FacturXLevel) -> Self:
        """Say which Factur-X level the XML is written at; needed with :meth:`xml`.

        Args:
            level: The level the XML declares.

        Returns:
            This builder.
        """
        return self._set_stage_option("level", level)

    def document_type(self, document_type: str) -> Self:
        """Say which kind of Factur-X document the XML is; ``"INVOICE"`` by default.

        Args:
            document_type: The document type, such as ``"CREDIT_NOTE"``.

        Returns:
            This builder.
        """
        return self._set_stage_option("document_type", document_type)

    @configuration_node
    def drop_signatures(self, drop: bool = True) -> Self:
        """Let a signed PDF be repaired: no signature survives a new file, so each is dropped.

        Args:
            drop: Whether signatures are dropped rather than the PDF refused.

        Returns:
            This builder.
        """
        return self._set_stage_option("drop_signatures", drop)
