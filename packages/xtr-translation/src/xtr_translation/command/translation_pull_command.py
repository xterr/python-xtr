"""``translation:pull``: the messages a provider holds, written into the local translation files."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Annotated, Final, final

from xtr_console import ConsoleStyle, ExitCode, Option, as_command, escape

from xtr_translation.catalogue import TargetOperation
from xtr_translation.message_catalogue import MessageCatalogue
from xtr_translation.provider import TranslationProviderCollection
from xtr_translation.reader import TranslationReaderInterface
from xtr_translation.writer import TranslationWriterInterface

from ._translation_helpers import (
    pick_provider,
    provider_domains,
    provider_label,
    read_local_translations,
)

__all__ = ["TranslationPullCommand"]

# The XLIFF formats a version is picked by; any other format is a writer's format name as is.
_XLIFF_FORMATS: Final = {"xlf12": ("xlf", "1.2"), "xlf20": ("xlf", "2.0")}


@as_command("translation:pull")
@final
class TranslationPullCommand:
    """Pulls the translations a provider holds into the local translation files.

    A container builds it with the configured providers, the reader and writer of translation
    files, the default locale, the translation directories and the enabled locales. Files are
    written to the last translation directory, the application's own.
    """

    __slots__ = (
        "_default_locale",
        "_enabled_locales",
        "_provider_collection",
        "_reader",
        "_translation_paths",
        "_writer",
    )

    def __init__(  # noqa: PLR0913, PLR0917 -- one parameter per service and setting the command reads
        self,
        provider_collection: TranslationProviderCollection,
        writer: TranslationWriterInterface,
        reader: TranslationReaderInterface,
        default_locale: str,
        translation_paths: Sequence[str] = (),
        enabled_locales: Sequence[str] = (),
    ) -> None:
        """Pull from the providers of ``provider_collection``.

        Args:
            provider_collection: The configured providers, by name.
            writer: What writes a catalogue out in a format.
            reader: What reads the files of a directory into a catalogue.
            default_locale: The locale the message ids are written in.
            translation_paths: The translation directories; the last is written to.
            enabled_locales: The locales pulled when none is named.
        """
        self._provider_collection = provider_collection
        self._writer = writer
        self._reader = reader
        self._default_locale = default_locale
        self._translation_paths = tuple(translation_paths)
        self._enabled_locales = tuple(enabled_locales)

    async def __call__(  # noqa: PLR0913 -- one parameter per argument and option of the command
        self,
        io: ConsoleStyle,
        provider: str | None = None,
        *,
        force: bool = False,
        intl_icu: bool = False,
        domains: list[str] | None = None,
        locales: list[str] | None = None,
        output_format: Annotated[str, Option(name="--format")] = "xlf12",
        as_tree: int | None = None,
    ) -> int:
        """Pull translations from a provider.

        Only new translations are pulled: those a local file already holds are kept. With
        [green]--force[/green], the local files of the domains and locales pulled are replaced
        by what the provider holds, so a message it lacks is removed:

          <script> translation:pull remote --force --domains messages --domains validators --locales en

        Files of other domains and locales are left alone.

        Args:
            io: Where the command writes.
            provider: The provider to pull from; the only one configured when left out
            force: Replace the local translations with the provider's, removing those it lacks
            intl_icu: With --force, write the messages to the domain's +intl-icu files
            domains: The domains to pull; those configured for the provider by default
            locales: The locales to pull; the enabled locales by default
            output_format: The format the files are written in
            as_tree: Write the messages as a tree, inline from this depth on (yaml only)
        """  # noqa: E501 -- the help shows the command line whole, as it is typed
        picked = pick_provider(self._provider_collection, provider, io)
        if picked is None:
            return ExitCode.INVALID
        pulled_locales = locales or list(self._enabled_locales)
        if not pulled_locales:
            io.error(
                'Name the locales to pull with --locales, or set "http_kernel.enabled_locales".'
            )
            return ExitCode.INVALID
        if not self._translation_paths:
            io.error('No translation directory to write to: set "translation.default_path".')
            return ExitCode.INVALID
        if intl_icu and not force:
            io.note(
                "--intl-icu option only has an effect when used with --force. "
                "Here, it will be ignored."
            )
        pulled_domains = domains or provider_domains(picked)
        writer_format, xliff_version = _XLIFF_FORMATS.get(output_format, (output_format, "1.2"))
        options: dict[str, object] = {
            "path": self._translation_paths[-1],
            "xliff_version": xliff_version,
            "default_locale": self._default_locale,
            "as_tree": bool(as_tree),
        }
        if as_tree:
            options["inline"] = as_tree

        # Everything is read before anything is written, so a provider failing leaves the
        # local files as they were.
        provider_translations = await picked.read(pulled_domains, pulled_locales)
        label = f'"{provider_label(picked)}"'
        scope = (
            f'(for "{", ".join(pulled_locales)}" locale(s), and '
            f'"{", ".join(pulled_domains)}" domain(s)).'
        )

        if force:
            for catalogue in provider_translations.get_catalogues():
                operation = TargetOperation(MessageCatalogue(catalogue.get_locale()), catalogue)
                if intl_icu:
                    operation.move_messages_to_intl_domains_if_possible()
                self._writer.write(operation.get_result(), writer_format, options)
            io.success(escape(f"Local translations have been updated from {label} {scope}"))
            return ExitCode.SUCCESS

        local_translations = read_local_translations(
            self._reader, pulled_locales, pulled_domains, self._translation_paths
        )
        local_translations.add_bag(provider_translations.diff(local_translations))
        for catalogue in local_translations.get_catalogues():
            self._writer.write(catalogue, writer_format, options)
        io.success(escape(f"New translations from {label} have been written locally {scope}"))
        return ExitCode.SUCCESS
