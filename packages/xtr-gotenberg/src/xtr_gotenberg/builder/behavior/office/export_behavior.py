"""What LibreOffice exports of a document beside its pages."""

from __future__ import annotations

from abc import ABC
from typing import Self

from xtr_gotenberg.builder.builder_interface import BuilderInterface
from xtr_gotenberg.decorator import configuration_node

__all__ = ["ExportBehavior"]


class ExportBehavior(BuilderInterface, ABC):
    """What LibreOffice exports of a document beside its pages.

    Its form fields, bookmarks, comments, notes pages, hidden slides and transitions, its
    links, and the document itself. Each option turns on with a bare call, and off when
    given ``False``; one left alone is Gotenberg's own.
    """

    @configuration_node
    def export_form_fields(self, export: bool = True) -> Self:
        """Export form fields as fields a reader fills in, rather than their values only.

        Args:
            export: Whether they are; Gotenberg's own is ``True``.

        Returns:
            This builder.
        """
        self.get_body_bag().set("exportFormFields", export)
        return self

    @configuration_node
    def allow_duplicate_field_names(self, allow: bool = True) -> Self:
        """Let several form fields share a name.

        Args:
            allow: Whether they may; Gotenberg's own is ``False``.

        Returns:
            This builder.
        """
        self.get_body_bag().set("allowDuplicateFieldNames", allow)
        return self

    @configuration_node
    def native_bookmarks(self, export: bool = True) -> Self:
        """Export the bookmarks LibreOffice builds from the document's headings.

        Args:
            export: Whether they are; Gotenberg's own is ``True``.

        Returns:
            This builder.
        """
        self.get_body_bag().set("nativeBookmarks", export)
        return self

    @configuration_node
    def export_bookmarks_to_pdf_destination(self, export: bool = True) -> Self:
        """Export the document's own bookmarks as named destinations links can point to.

        Writer's bookmarks are such; the headings building the outline are not.

        Args:
            export: Whether they are; Gotenberg's own is ``False``.

        Returns:
            This builder.
        """
        self.get_body_bag().set("exportBookmarksToPdfDestination", export)
        return self

    @configuration_node
    def export_placeholders(self, export: bool = True) -> Self:
        """Show the markings of placeholder fields; the placeholders exported do nothing.

        Args:
            export: Whether they are shown; Gotenberg's own is ``False``.

        Returns:
            This builder.
        """
        self.get_body_bag().set("exportPlaceholders", export)
        return self

    @configuration_node
    def export_notes(self, export: bool = True) -> Self:
        """Export the comments as PDF annotations.

        Args:
            export: Whether they are; Gotenberg's own is ``False``.

        Returns:
            This builder.
        """
        self.get_body_bag().set("exportNotes", export)
        return self

    @configuration_node
    def export_notes_in_margin(self, export: bool = True) -> Self:
        """Print the comments in the margin of the page.

        Args:
            export: Whether they are; Gotenberg's own is ``False``.

        Returns:
            This builder.
        """
        self.get_body_bag().set("exportNotesInMargin", export)
        return self

    @configuration_node
    def export_notes_pages(self, export: bool = True) -> Self:
        """Add the notes pages of a presentation.

        Args:
            export: Whether they are; Gotenberg's own is ``False``.

        Returns:
            This builder.
        """
        self.get_body_bag().set("exportNotesPages", export)
        return self

    @configuration_node
    def export_only_notes_pages(self, export: bool = True) -> Self:
        """Export the notes pages of a presentation only, with :meth:`export_notes_pages`.

        Args:
            export: Whether only they are; Gotenberg's own is ``False``.

        Returns:
            This builder.
        """
        self.get_body_bag().set("exportOnlyNotesPages", export)
        return self

    @configuration_node
    def export_hidden_slides(self, export: bool = True) -> Self:
        """Export the slides a presentation hides from its slide show.

        Args:
            export: Whether they are; Gotenberg's own is ``False``.

        Returns:
            This builder.
        """
        self.get_body_bag().set("exportHiddenSlides", export)
        return self

    @configuration_node
    def use_transition_effects(self, use: bool = True) -> Self:
        """Export the transitions between the slides of a presentation.

        Args:
            use: Whether they are; Gotenberg's own is ``True``.

        Returns:
            This builder.
        """
        self.get_body_bag().set("useTransitionEffects", use)
        return self

    @configuration_node
    def convert_ooo_target_to_pdf_target(self, convert: bool = True) -> Self:
        """Point links to OpenDocument files at the PDFs of the same name.

        A link to ``.odt``, ``.ods``, ``.odp`` or ``.odg`` then ends in ``.pdf``.

        Args:
            convert: Whether they are; Gotenberg's own is ``False``.

        Returns:
            This builder.
        """
        self.get_body_bag().set("convertOooTargetToPdfTarget", convert)
        return self

    @configuration_node
    def export_links_relative_fsys(self, export: bool = True) -> Self:
        """Export ``file://`` links relative to the document.

        Args:
            export: Whether they are; Gotenberg's own is ``False``.

        Returns:
            This builder.
        """
        self.get_body_bag().set("exportLinksRelativeFsys", export)
        return self

    @configuration_node
    def add_original_document_as_stream(self, add: bool = True) -> Self:
        """Embed the document in its PDF, for archiving.

        LibreOffice saves it again as OpenDocument, and names it ``Original.odt``, whatever
        was uploaded.

        Args:
            add: Whether it is; Gotenberg's own is ``False``.

        Returns:
            This builder.
        """
        self.get_body_bag().set("addOriginalDocumentAsStream", add)
        return self
