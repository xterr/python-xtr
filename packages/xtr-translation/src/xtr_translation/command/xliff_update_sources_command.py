"""``translation:update-xliff-sources``: each XLIFF source set to the default locale's text."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Annotated, Final, cast, final

from xtr_console import ConsoleStyle, ExitCode, Option, as_command, escape

from xtr_translation.message_catalogue import MessageCatalogue
from xtr_translation.message_catalogue_interface import INTL_DOMAIN_SUFFIX
from xtr_translation.reader import TranslationReaderInterface
from xtr_translation.writer import TranslationWriterInterface

from ._translation_helpers import read_local_translations

__all__ = ["XliffUpdateSourcesCommand"]

_FORMATS: Final = {"xlf12": ("xlf", "1.2"), "xlf20": ("xlf", "2.0")}


@as_command("translation:update-xliff-sources")
@final
class XliffUpdateSourcesCommand:
    """Sets the source of each XLIFF unit to the default locale's text of its message.

    A translator then reads, beside each target, the text it translates rather than the id.
    A container builds it with the reader and writer of translation files, the default locale,
    the translation directories and the enabled locales.
    """

    __slots__ = (
        "_default_locale",
        "_enabled_locales",
        "_reader",
        "_translation_paths",
        "_writer",
    )

    def __init__(
        self,
        writer: TranslationWriterInterface,
        reader: TranslationReaderInterface,
        default_locale: str,
        translation_paths: Sequence[str] = (),
        enabled_locales: Sequence[str] = (),
    ) -> None:
        """Update the files under ``translation_paths``.

        Args:
            writer: What writes a catalogue out in a format.
            reader: What reads the files of a directory into a catalogue.
            default_locale: The locale whose texts become the sources.
            translation_paths: The directories updated when none is named.
            enabled_locales: The locales updated when none is named.
        """
        self._writer = writer
        self._reader = reader
        self._default_locale = default_locale
        self._translation_paths = tuple(translation_paths)
        self._enabled_locales = tuple(enabled_locales)

    async def __call__(
        self,
        io: ConsoleStyle,
        *paths: str,
        output_format: Annotated[str, Option(name="--format")] = "xlf12",
        domains: list[str] | None = None,
        locales: list[str] | None = None,
    ) -> int:
        """Update source tags with default locale targets in XLIFF files.

        Directories to update may be named; the translation directories are updated otherwise:

          <script> translation:update-xliff-sources path/to/dir path/to/another/dir

        [green]--locales[/green] restricts the update to some locales, the default one included,
        and [green]--domains[/green] to some domains; every domain of those locales by default.

        Args:
            io: Where the command writes.
            paths: Directories to look for translations in
            output_format: The XLIFF version written, xlf12 or xlf20
            domains: The domains to update
            locales: The locales to update; the enabled locales by default
        """
        if output_format not in _FORMATS:
            available = ", ".join(f'"{name}"' for name in _FORMATS)
            io.error(
                escape(f'Unknown format "{output_format}". Available formats are: {available}.')
            )
            return ExitCode.INVALID
        writer_format, xliff_version = _FORMATS[output_format]
        updated_locales = locales or list(self._enabled_locales)
        if not updated_locales:
            io.error(
                "No locales provided in --locales options and no defaults provided to the command."
            )
            return ExitCode.INVALID
        directories = paths or self._translation_paths
        if not directories:
            io.error("No paths given in arguments, and no default paths provided to the command.")
            return ExitCode.INVALID

        io.title("XLIFF Source Tag Updater")
        for directory in directories:
            io.text(f"Updating XLIFF files in [green]{escape(directory)}[/green]...")
            self._update(
                io, directory, updated_locales, domains or [], (writer_format, xliff_version)
            )
        io.success("Operation succeeded.")
        return ExitCode.SUCCESS

    def _update(
        self,
        io: ConsoleStyle,
        directory: str,
        locales: Sequence[str],
        domains: Sequence[str],
        output: tuple[str, str],
    ) -> None:
        """Update the sources of ``locales`` in the files of ``directory``, then write them."""
        bag = read_local_translations(
            self._reader,
            list(dict.fromkeys([*locales, self._default_locale])),
            domains,
            [directory],
        )
        default_catalogue = bag.get_catalogue(self._default_locale)
        for locale in locales:
            # The bag holds only catalogues read here, each a MessageCatalogue.
            catalogue = cast("MessageCatalogue", bag.get_catalogue(locale))
            if not catalogue.get_domains():
                io.warning(escape(f'No messages found for locale "{locale}".'))
                continue
            updated = 0
            for domain in catalogue.get_domains():
                intl_messages = catalogue.all(domain + INTL_DOMAIN_SUFFIX)
                for key in catalogue.all(domain):
                    if not default_catalogue.has(key, domain):
                        continue
                    # An ICU message's metadata is kept, and written, under its own domain.
                    bucket = domain + INTL_DOMAIN_SUFFIX if key in intl_messages else domain
                    metadata = dict(_metadata(catalogue, key, bucket))
                    source = default_catalogue.get(key, domain)
                    if metadata.get("source") != source:
                        updated += 1
                        metadata["source"] = source
                        catalogue.set_metadata(key, metadata, bucket)
            if not updated:
                io.info(escape(f'All source tags are already up-to-date for locale "{locale}".'))
                continue
            writer_format, xliff_version = output
            self._writer.write(
                catalogue,
                writer_format,
                {
                    "path": directory,
                    "default_locale": self._default_locale,
                    "xliff_version": xliff_version,
                },
            )
            plural = "s" if updated > 1 else ""
            io.info(escape(f'Updated {updated} source tag{plural} for locale "{locale}".'))


def _metadata(catalogue: MessageCatalogue, key: str, domain: str) -> dict[str, object]:
    """Return the metadata of message ``key`` in ``domain``; empty when it has none."""
    value = catalogue.get_metadata(key, domain)
    return cast("dict[str, object]", value) if isinstance(value, dict) else {}
