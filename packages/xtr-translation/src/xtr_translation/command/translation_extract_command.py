"""``translation:extract``: the messages code uses, listed or merged into the translation files."""

from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path
from typing import TYPE_CHECKING, Annotated, Final, Protocol, cast, final, runtime_checkable

from xtr_console import Argument, ConsoleStyle, ExitCode, Option, Range, as_command, escape

from xtr_translation.catalogue.merge_operation import MergeOperation
from xtr_translation.catalogue.target_operation import TargetOperation
from xtr_translation.exception import InvalidArgumentError
from xtr_translation.extractor.extractor_interface import ExtractorInterface
from xtr_translation.message_catalogue import MessageCatalogue
from xtr_translation.message_catalogue_interface import INTL_DOMAIN_SUFFIX
from xtr_translation.reader.translation_reader_interface import TranslationReaderInterface
from xtr_translation.writer.translation_writer_interface import TranslationWriterInterface

from ._source_paths import SourcePaths, extract_messages, load_messages

if TYPE_CHECKING:
    from xtr_translation.catalogue.abstract_operation import AbstractOperation

__all__ = ["TranslationExtractCommand"]

_ASC: Final = "asc"
_DESC: Final = "desc"
_SORT_ORDERS: Final = (_ASC, _DESC)
_FORMATS: Final = {"xlf12": ("xlf", "1.2"), "xlf20": ("xlf", "2.0")}
# What a message found in code starts with under --no-fill, until it is emptied before writing.
_NO_FILL_PREFIX: Final = "\0NoFill\0"


@runtime_checkable
class _FormatsAware(Protocol):
    """A writer listing the formats it writes."""

    def get_formats(self) -> list[str]: ...


@as_command("translation:extract")
@final
class TranslationExtractCommand:
    """Finds the messages code uses, and lists them or adds the new ones to the translation files.

    A message found in code and in no file is new; with ``--clean``, a message in a file and no
    longer found in code is obsolete and dropped.
    """

    __slots__ = ("_default_locale", "_extractor", "_formats", "_paths", "_reader", "_writer")

    def __init__(  # noqa: PLR0913 -- the three services and the default locale, then one parameter per setting
        self,
        writer: TranslationWriterInterface,
        reader: TranslationReaderInterface,
        extractor: ExtractorInterface,
        default_locale: str,
        *,
        default_translations_path: str | None = None,
        translations_paths: tuple[str, ...] = (),
        code_paths: tuple[str, ...] = (),
        bundle_directories: Mapping[str, str] | None = None,
    ) -> None:
        """Merge what ``extractor`` finds in code into what ``reader`` reads, written by ``writer``.

        Args:
            writer: Writes the translation files; it must list the formats it writes.
            reader: Reads the translation files.
            extractor: Finds the messages the code uses.
            default_locale: The locale the messages are written in, in the source of a file.
            default_translations_path: The application's own translations directory.
            translations_paths: More directories of translation files.
            code_paths: The files and directories of code searched for messages.
            bundle_directories: Each bundle's package directory, by bundle name.

        Raises:
            InvalidArgumentError: If ``writer`` does not list the formats it writes.
        """
        if not isinstance(writer, _FormatsAware):
            raise InvalidArgumentError(
                f'The writer "{type(writer).__name__}" does not list the formats it writes: it '
                "must define get_formats()."
            )
        self._formats: _FormatsAware = writer
        self._writer = writer
        self._reader = reader
        self._extractor = extractor
        self._default_locale = default_locale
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
        prefix: Annotated[str, Option(help="Override the default prefix")] = "__",
        no_fill: Annotated[
            bool, Option(help="Extract translation keys without filling in values")
        ] = False,
        output_format: Annotated[
            str, Option(name="--format", help="Override the default output format")
        ] = "xlf12",
        dump_messages: Annotated[
            bool, Option(help="Should the messages be dumped in the console")
        ] = False,
        force: Annotated[bool, Option(help="Should the extract be done")] = False,
        clean: Annotated[bool, Option(help="Should clean not found messages")] = False,
        domain: Annotated[str | None, Option(help="Specify the domain to extract")] = None,
        sort: Annotated[
            str | None, Option(help="Return list of messages sorted alphabetically")
        ] = None,
        as_tree: Annotated[
            int | None,
            Option(
                help="Dump the messages as a tree-like structure: The given value defines the "
                "level where to switch to inline YAML",
                validator=Range(gte=1),
            ),
        ] = None,
    ) -> int:
        """Extract missing translations keys from code to translation files.

        The [green]translation:extract[/green] command extracts the messages the code of a
        bundle, or of the application, uses. It lists them, or merges the new ones into the
        translation files.

        A new message is written with a prefix before its id; with [green]--no-fill[/green] it
        is written empty instead, and [green]--prefix[/green] has no effect.

        Against a bundle:  [green]<script> translation:extract --dump-messages en acme[/green]
        Against the application:  [green]<script> translation:extract --force --prefix="new_" fr[/green]
        Sorted:  [green]<script> translation:extract --dump-messages --sort=asc en[/green]
        As a YAML tree:  [green]<script> translation:extract --force --format=yaml --as-tree=3 en[/green]

        Args:
            io: Where the command writes.
            locale: The locale.
            bundle: The bundle name or directory where to load the messages.
            prefix: Override the default prefix.
            no_fill: Extract translation keys without filling in values.
            output_format: Override the default output format.
            dump_messages: Should the messages be dumped in the console.
            force: Should the extract be done.
            clean: Should clean not found messages.
            domain: Specify the domain to extract.
            sort: Return list of messages sorted alphabetically.
            as_tree: Dump the messages as a tree-like structure: The given value defines the
                level where to switch to inline YAML.

        Raises:
            InvalidArgumentError: If ``bundle`` is neither a bundle nor a directory holding
                translations, or there is no code to search.
        """  # noqa: E501 -- the help shows each command line whole, as it is typed
        if not force and not dump_messages:
            io.error("You must choose one of --force or --dump-messages")
            return ExitCode.FAILURE
        written_format, xliff_version = _FORMATS.get(output_format, (output_format, "1.2"))
        supported = self._formats.get_formats()
        if written_format not in supported:
            io.error(
                "Wrong output format\n"
                f"Supported formats are: {escape(', '.join(supported))}, xlf12 and xlf20."
            )
            return ExitCode.FAILURE

        translations_paths, code_paths, name = self._paths.resolve(bundle)
        io.title("Translation Messages Extractor and Dumper")
        io.text(
            f'// Generating "[green]{escape(locale)}[/green]" translation files for '
            f'"[green]{escape(name or "default directory")}[/green]"'
        )
        io.text("// Parsing code...")
        self._extractor.set_prefix(_NO_FILL_PREFIX if no_fill else prefix)
        extracted = extract_messages(self._extractor, locale, code_paths)
        io.text("// Loading translation files...")
        current = load_messages(self._reader, locale, translations_paths)
        if domain is not None:
            current = _filtered(current, domain)
            extracted = _filtered(extracted, domain)
        operation: AbstractOperation = (
            TargetOperation(current, extracted) if clean else MergeOperation(current, extracted)
        )
        if not operation.get_domains():
            io.warning("No translation messages were found.")
            return ExitCode.SUCCESS
        operation.move_messages_to_intl_domains_if_possible(operation.NEW_BATCH)
        order = None if sort is None else sort.lower()
        if order is not None and order not in _SORT_ORDERS:
            io.error(f"Wrong sort order\nSupported formats are: {', '.join(_SORT_ORDERS)}.")
            return ExitCode.FAILURE

        result = "Translation files were successfully updated"
        if dump_messages:
            count = _dump(io, operation, descending=order == _DESC)
            if written_format == "xlf":
                io.text(f"// Xliff output version is [green]{xliff_version}[/green]")
            result = f"{count} message{' was' if count == 1 else 's were'} successfully extracted"

        if force:
            io.text("// Writing files...")
            options: dict[str, object] = {
                "path": _write_target(translations_paths),
                "default_locale": self._default_locale,
                "xliff_version": xliff_version,
                **({} if as_tree is None else {"as_tree": True, "inline": as_tree}),
            }
            catalogue = _prepared(operation.get_result(), order, no_fill=no_fill)
            self._writer.write(catalogue, written_format, options)
            if dump_messages:
                result += " and translation files were updated"

        io.success(f"{result}.")
        return ExitCode.SUCCESS


def _write_target(translations_paths: list[str]) -> str:
    """Return the last translations directory that exists, else the last one configured.

    Raises:
        InvalidArgumentError: If no translations directory is configured at all.
    """
    if not translations_paths:
        raise InvalidArgumentError(
            'There is no directory to write translations to: set "translation.default_path".'
        )
    existing = [path for path in translations_paths if Path(path).is_dir()]
    return existing[-1] if existing else translations_paths[-1]


def _prepared(catalogue: MessageCatalogue, order: str | None, *, no_fill: bool) -> MessageCatalogue:
    """Return ``catalogue`` sorted as asked, with the messages found under --no-fill emptied."""
    if order is not None:
        catalogue = _sorted(catalogue, descending=order == _DESC)
    if no_fill:
        _empty_no_fill_messages(catalogue)
    return catalogue


def _dump(io: ConsoleStyle, operation: AbstractOperation, *, descending: bool) -> int:
    """List the messages of each domain, the new in green and the obsolete in red; count them."""
    total = 0
    io.newline()
    for domain in operation.get_domains():
        new = operation.get_new_messages(domain)
        listed = [
            *(
                (message_id, "")
                for message_id in operation.get_messages(domain)
                if message_id not in new
            ),
            *((message_id, "green") for message_id in new),
            *((message_id, "red") for message_id in operation.get_obsolete_messages(domain)),
        ]
        listed.sort(key=lambda item: item[0], reverse=descending)
        count = len(listed)
        io.section(
            f'Messages extracted for domain "[green]{escape(domain)}[/green]" '
            f"({count} message{'s' if count > 1 else ''})"
        )
        io.listing(
            f"[{color}]{escape(message_id)}[/{color}]" if color else escape(message_id)
            for message_id, color in listed
        )
        total += count
    return total


def _filtered(catalogue: MessageCatalogue, domain: str) -> MessageCatalogue:
    """Return the messages of ``domain`` alone, each kept in its ICU or plain bucket."""
    filtered = MessageCatalogue(catalogue.get_locale())
    for bucket, messages in _buckets(catalogue, domain):
        if messages:
            filtered.add(messages, bucket)
        _copy_metadata(catalogue, filtered, bucket)
    for resource in catalogue.get_resources():
        filtered.add_resource(resource)
    return filtered


def _sorted(catalogue: MessageCatalogue, *, descending: bool) -> MessageCatalogue:
    """Return ``catalogue`` with the messages of each bucket in order of their ids."""
    ordered = MessageCatalogue(catalogue.get_locale())
    for domain in catalogue.get_domains():
        for bucket, messages in _buckets(catalogue, domain):
            if messages:
                ordered.add(dict(sorted(messages.items(), reverse=descending)), bucket)
            _copy_metadata(catalogue, ordered, bucket)
    for resource in catalogue.get_resources():
        ordered.add_resource(resource)
    return ordered


def _buckets(
    catalogue: MessageCatalogue, domain: str
) -> tuple[tuple[str, dict[str, str]], tuple[str, dict[str, str]]]:
    """Return the ICU messages of ``domain``, then its plain ones, each under its bucket name."""
    intl_domain = domain + INTL_DOMAIN_SUFFIX
    intl = catalogue.all(intl_domain)
    plain = {key: value for key, value in catalogue.all(domain).items() if key not in intl}
    return (intl_domain, intl), (domain, plain)


def _copy_metadata(source: MessageCatalogue, target: MessageCatalogue, domain: str) -> None:
    metadata = source.get_metadata("", domain)
    if isinstance(metadata, Mapping):
        for key, value in cast("Mapping[str, object]", metadata).items():
            target.set_metadata(key, value, domain)


def _empty_no_fill_messages(catalogue: MessageCatalogue) -> None:
    """Empty every message written with the no-fill prefix, whichever bucket it is in."""
    for domain in catalogue.get_domains():
        for bucket, messages in _buckets(catalogue, domain):
            for message_id, message in messages.items():
                if message.startswith(_NO_FILL_PREFIX):
                    catalogue.set(message_id, "", bucket)
