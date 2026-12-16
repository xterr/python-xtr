"""The builder writing the document information of each PDF."""

from __future__ import annotations

from typing import Self, final

from xtr_gotenberg.decorator import configuration_node
from xtr_gotenberg.stage import SetMetadataStage

from ._stage_options import StageOptionsBuilder

__all__ = ["SetMetadataPdfBuilder"]


@final
class SetMetadataPdfBuilder(StageOptionsBuilder, stage=SetMetadataStage):
    """Writes the document information of each PDF: its title, author and dates.

    Sends to ``forms/pdf/set-metadata``, the options of
    :class:`~xtr_gotenberg.stage.SetMetadataStage`. Only the entries given are written; the
    others keep what each PDF holds. Who writes the documents and with what — the author, the
    creator, the producer — may be configured once for every document; what each document is
    about is given for each.
    """

    def title(self, title: str) -> Self:
        """Give the title a reader shows in place of the file name.

        Args:
            title: Such as ``"Annual report"``.

        Returns:
            This builder.
        """
        return self._set_stage_option("title", title)

    @configuration_node
    def author(self, author: str) -> Self:
        """Give the person or the organisation the document is by.

        Args:
            author: Such as ``"Ada Lovelace"``.

        Returns:
            This builder.
        """
        return self._set_stage_option("author", author)

    def subject(self, subject: str) -> Self:
        """Say what the document is about.

        Args:
            subject: Such as ``"The accounts of 2026"``.

        Returns:
            This builder.
        """
        return self._set_stage_option("subject", subject)

    def keywords(self, keywords: str) -> Self:
        """Give the words the document is searched by.

        Args:
            keywords: The words, as one text, such as ``"report, 2026"``.

        Returns:
            This builder.
        """
        return self._set_stage_option("keywords", keywords)

    @configuration_node
    def creator(self, creator: str) -> Self:
        """Name the application the document was written in.

        Args:
            creator: Such as ``"Billing"``.

        Returns:
            This builder.
        """
        return self._set_stage_option("creator", creator)

    @configuration_node
    def producer(self, producer: str) -> Self:
        """Name the application that made the PDF.

        Args:
            producer: Such as ``"Gotenberg"``.

        Returns:
            This builder.
        """
        return self._set_stage_option("producer", producer)

    def creation_date(self, date: str) -> Self:
        """Say when the document was made.

        Args:
            date: A PDF date: ``D:`` and the year, then, each optional, the month, day, hours,
                minutes, seconds and offset, such as ``"D:20261001090000Z"``.

        Returns:
            This builder.
        """
        return self._set_stage_option("creation_date", date)

    def mod_date(self, date: str) -> Self:
        """Say when the document was last changed.

        Args:
            date: A PDF date, such as ``"D:20261001090000+01'00'"``.

        Returns:
            This builder.
        """
        return self._set_stage_option("mod_date", date)
