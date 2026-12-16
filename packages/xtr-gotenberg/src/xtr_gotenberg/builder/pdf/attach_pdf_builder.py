"""The builder embedding a file in each PDF."""

from __future__ import annotations

from typing import TYPE_CHECKING, Self, final

from xtr_gotenberg.builder.behavior._upload import upload
from xtr_gotenberg.decorator import configuration_node
from xtr_gotenberg.enumeration import AttachmentRelationship
from xtr_gotenberg.stage import AttachStage

from ._stage_options import StageOptionsBuilder

if TYPE_CHECKING:
    from xtr_gotenberg.builder.behavior._upload import FileSource

__all__ = ["AttachPdfBuilder"]


@final
class AttachPdfBuilder(StageOptionsBuilder, stage=AttachStage):
    """Embeds a file in each PDF — the data of an invoice, the source of a report.

    Sends to ``forms/pdf/attach``, the options of :class:`~xtr_gotenberg.stage.AttachStage`.
    The file given to :meth:`file` is uploaded with the PDFs, whatever its kind, and only
    read from.
    """

    def file(self, source: FileSource) -> Self:
        """Give the file to embed.

        It is named, uploaded and found by Gotenberg under its last segment, its control
        characters dropped, composed to NFC; the PDFs to work on are sorted around it.

        Args:
            source: A path, a :class:`~xtr_http_client_contracts.MultipartFile`, or a name
                with its bytes.

        Returns:
            This builder.

        Raises:
            InvalidBuilderConfigurationError: When it is none of these kinds, a path names no
                file, or the file has no name left once sanitized.
        """
        return self._set_stage_option("file", upload(source))

    def name(self, name: str) -> Self:
        """Give the name the PDF lists the file under; the upload's name by default.

        Args:
            name: Such as ``"factur-x.xml"``.

        Returns:
            This builder.
        """
        return self._set_stage_option("name", name)

    def mime_type(self, mime_type: str) -> Self:
        """Say what kind of file it is.

        Args:
            mime_type: Such as ``"text/xml"``.

        Returns:
            This builder.
        """
        return self._set_stage_option("mime_type", mime_type)

    @configuration_node
    def relationship(self, relationship: AttachmentRelationship) -> Self:
        """Make the file a PDF/A-3 associated file, related to the document this way.

        Args:
            relationship: Such as :attr:`AttachmentRelationship.DATA`, for the data an
                electronic invoice carries.

        Returns:
            This builder.
        """
        return self._set_stage_option("relationship", relationship)
