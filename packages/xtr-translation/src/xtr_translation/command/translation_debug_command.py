"""``debug:translation``: the messages code uses, compared with those translated."""

from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Annotated, Final, Protocol, final, runtime_checkable

from xtr_console import Argument, ConsoleStyle, ExitCode, Option, as_command, escape
from xtr_translation_contracts import TranslatorInterface

from xtr_translation.catalogue.merge_operation import MergeOperation
from xtr_translation.extractor.extractor_interface import ExtractorInterface
from xtr_translation.message_catalogue import MessageCatalogue
from xtr_translation.reader.translation_reader_interface import TranslationReaderInterface

from ._source_paths import SourcePaths, extract_messages, load_messages

__all__ = ["TranslationDebugCommand"]

_PREVIEW_LENGTH: Final = 40


@runtime_checkable
class _FallbackAware(Protocol):
    """A translator naming the locales its messages fall back to."""

    def get_fallback_locales(self) -> list[str]: ...


@as_command("debug:translation")
@final
class TranslationDebugCommand:
    """Shows the messages of a locale code uses or files translate, and how the two disagree.

    A message is missing when code uses it but no file translates it, unused when a file
    translates it but no code uses it, and reported too when it reads the same as in a
    fallback locale. The exit code says what was found, one bit per finding, so a script can
    tell them apart.
    """

    #: Nothing to report: no message is used nor translated.
    EXIT_CODE_GENERAL_ERROR: Final = 64
    #: Some message is used but not translated.
    EXIT_CODE_MISSING: Final = 65
    #: Some message is translated but not used.
    EXIT_CODE_UNUSED: Final = 66
    #: Some message reads the same as in a fallback locale.
    EXIT_CODE_FALLBACK: Final = 68
    MESSAGE_MISSING: Final = 0
    MESSAGE_UNUSED: Final = 1
    MESSAGE_EQUALS_FALLBACK: Final = 2

    __slots__ = ("_extractor", "_paths", "_reader", "_translator")

    def __init__(  # noqa: PLR0913 -- the three services, then one parameter per setting
        self,
        translator: TranslatorInterface,
        reader: TranslationReaderInterface,
        extractor: ExtractorInterface,
        *,
        default_translations_path: str | None = None,
        translations_paths: tuple[str, ...] = (),
        code_paths: tuple[str, ...] = (),
        bundle_directories: Mapping[str, str] | None = None,
    ) -> None:
        """Compare what ``extractor`` finds in code with what ``reader`` reads from files.

        Args:
            translator: The translator whose fallback locales are compared with.
            reader: Reads the translation files.
            extractor: Finds the messages the code uses.
            default_translations_path: The application's own translations directory.
            translations_paths: More directories of translation files.
            code_paths: The files and directories of code searched for messages.
            bundle_directories: Each bundle's package directory, by bundle name.
        """
        self._translator = translator
        self._reader = reader
        self._extractor = extractor
        self._paths = SourcePaths(
            default_translations_path,
            translations_paths,
            code_paths,
            dict(bundle_directories or {}),
        )

    def __call__(  # noqa: PLR0913 -- one parameter per argument and option of the command
        self,
        io: ConsoleStyle,
        locale: Annotated[str, Argument(help="The locale")],
        bundle: Annotated[
            str | None, Argument(help="The bundle name or directory where to load the messages")
        ] = None,
        *,
        domain: Annotated[str | None, Option(help="The messages domain")] = None,
        only_missing: Annotated[bool, Option(help="Display only missing messages")] = False,
        only_unused: Annotated[bool, Option(help="Display only unused messages")] = False,
        all_bundles: Annotated[
            bool, Option(name="--all", help="Load messages from all registered bundles")
        ] = False,
    ) -> int:
        """Display translation messages information.

        The [green]debug:translation[/green] command finds the messages missing from the
        translation files or never used, and those reading the same as in a fallback locale,
        by comparing the code with the translation files of a bundle or of the application.

        A bundle's translations in a locale:  [green]<script> debug:translation en acme[/green]
        One domain only:  [green]<script> debug:translation --domain=messages en acme[/green]
        Missing messages only:  [green]<script> debug:translation --only-missing en acme[/green]
        Unused messages only:  [green]<script> debug:translation --only-unused en acme[/green]
        The application's translations:  [green]<script> debug:translation en[/green]
        Every bundle's as well:  [green]<script> debug:translation --all en[/green]

        Args:
            io: Where the command writes.
            locale: The locale.
            bundle: The bundle name or directory where to load the messages.
            domain: The messages domain.
            only_missing: Display only missing messages.
            only_unused: Display only unused messages.
            all_bundles: Load messages from all registered bundles.

        Raises:
            InvalidArgumentError: If ``bundle`` is neither a bundle nor a directory holding
                translations, or there is no code to search.
        """
        translations_paths, code_paths, _ = self._paths.resolve(bundle, all_bundles=all_bundles)
        extracted = extract_messages(self._extractor, locale, code_paths)
        current = load_messages(self._reader, locale, translations_paths)
        merged = MergeOperation(extracted, current).get_result()
        all_messages = {domain: merged.all(domain)} if domain is not None else merged.all()
        if not any(all_messages.values()):
            message = f'No defined or extracted messages for locale "{escape(locale)}"'
            if domain is not None:
                message += f' and domain "{escape(domain)}"'
            io.warning(message)
            return self.EXIT_CODE_GENERAL_ERROR

        fallbacks = self._fallback_catalogues(locale, translations_paths)
        headers = [
            "State",
            "Domain",
            "Id",
            f"Message Preview ({escape(locale)})",
            *(f"Fallback Message Preview ({escape(one.get_locale())})" for one in fallbacks),
        ]
        comparison = _Comparison(extracted, current, fallbacks)
        rows, exit_code = comparison.report(
            all_messages, only_missing=only_missing, only_unused=only_unused
        )
        io.table(headers, rows)
        return exit_code or ExitCode.SUCCESS

    def _fallback_catalogues(
        self, locale: str, translations_paths: list[str]
    ) -> list[MessageCatalogue]:
        """Return the catalogue of each fallback locale of the translator, read from the paths."""
        if not isinstance(self._translator, _FallbackAware):
            return []
        return [
            load_messages(self._reader, fallback, translations_paths)
            for fallback in self._translator.get_fallback_locales()
            if fallback != locale
        ]


@final
@dataclass(frozen=True, slots=True)
class _Comparison:
    """The messages code uses, those the files translate, and those of each fallback locale."""

    extracted: MessageCatalogue
    current: MessageCatalogue
    fallbacks: list[MessageCatalogue]

    def report(
        self,
        messages_by_domain: Mapping[str, Mapping[str, str]],
        *,
        only_missing: bool,
        only_unused: bool,
    ) -> tuple[list[list[str]], int]:
        """Return a row per message shown, and the exit code saying what was found."""
        exit_code = 0
        rows: list[list[str]] = []
        for domain, messages in messages_by_domain.items():
            for message_id in messages:
                usage = self._usage(message_id, domain)
                if usage == TranslationDebugCommand.MESSAGE_MISSING and not only_unused:
                    exit_code |= TranslationDebugCommand.EXIT_CODE_MISSING
                if usage == TranslationDebugCommand.MESSAGE_UNUSED and not only_missing:
                    exit_code |= TranslationDebugCommand.EXIT_CODE_UNUSED
                if (only_unused and usage != TranslationDebugCommand.MESSAGE_UNUSED) or (
                    only_missing and usage != TranslationDebugCommand.MESSAGE_MISSING
                ):
                    continue
                states = [] if usage is None else [usage]
                if self._equals_a_fallback(message_id, domain):
                    states.append(TranslationDebugCommand.MESSAGE_EQUALS_FALLBACK)
                    exit_code |= TranslationDebugCommand.EXIT_CODE_FALLBACK
                rows.append(self._row(message_id, domain, states))
        return rows, exit_code

    def _usage(self, message_id: str, domain: str) -> int | None:
        """Return whether the message is missing, unused, or neither."""
        translated = self.current.defines(message_id, domain)
        if self.extracted.defines(message_id, domain):
            return None if translated else TranslationDebugCommand.MESSAGE_MISSING
        return TranslationDebugCommand.MESSAGE_UNUSED if translated else None

    def _equals_a_fallback(self, message_id: str, domain: str) -> bool:
        value = self.current.get(message_id, domain)
        return any(
            one.defines(message_id, domain) and value == one.get(message_id, domain)
            for one in self.fallbacks
        )

    def _row(self, message_id: str, domain: str, states: list[int]) -> list[str]:
        return [
            " ".join(_STATES[state] for state in states),
            escape(domain),
            f"[bold cyan]{escape(message_id)}[/bold cyan]",
            escape(_preview(self.current.get(message_id, domain))),
            *(escape(_preview(one.get(message_id, domain))) for one in self.fallbacks),
        ]


_STATES: Final = {
    TranslationDebugCommand.MESSAGE_MISSING: "[white on red] missing [/white on red]",
    TranslationDebugCommand.MESSAGE_UNUSED: "[black on yellow] unused [/black on yellow]",
    TranslationDebugCommand.MESSAGE_EQUALS_FALLBACK: "[black on green] fallback [/black on green]",
}


def _preview(message: str) -> str:
    """Return ``message`` on one line, cut to the preview's length."""
    flat = re.sub(r"\s+", " ", message).strip()
    if len(flat) > _PREVIEW_LENGTH:
        return flat[: _PREVIEW_LENGTH - 3] + "..."
    return flat
