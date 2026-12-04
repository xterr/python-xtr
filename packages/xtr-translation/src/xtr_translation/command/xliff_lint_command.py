"""``lint:xliff``: XLIFF files checked for syntax, schema, and the locale their name carries."""

from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path
from typing import TYPE_CHECKING, Annotated, Final, Literal, TypedDict, final
from xml.parsers.expat import ErrorString, ExpatError

from xtr_console import ConsoleStyle, Option, as_command, escape

from xtr_translation.exception import InvalidArgumentError, InvalidResourceError
from xtr_translation.util.xliff_utils import parse_document, validate_schema

if TYPE_CHECKING:
    from collections.abc import Iterator, Sequence
    from xml.etree.ElementTree import Element

__all__ = ["XliffLintCommand"]

_EXTENSIONS: Final = frozenset({".xlf", ".xliff"})


class _Error(TypedDict):
    line: int
    column: int
    message: str


class _Checked(TypedDict):
    file: str | None
    valid: bool
    messages: list[_Error]


@as_command("lint:xliff")
@final
class XliffLintCommand:
    """Lints XLIFF files and reports the errors they hold.

    A file is checked for well-formed XML, against the XLIFF schema of its version, and for a
    name carrying the locale its target language names. Checking against the schemas needs the
    ``xliff`` extra.
    """

    __slots__ = ("_require_strict_file_names",)

    def __init__(self, require_strict_file_names: bool = True) -> None:
        """Lint files, requiring their names to end in ``.<locale>.xlf`` unless told otherwise.

        Args:
            require_strict_file_names: Whether the locale must come right before the extension;
                off, a name may also start with it, as ``<locale>.messages.xlf``.
        """
        self._require_strict_file_names = require_strict_file_names

    def __call__(
        self,
        io: ConsoleStyle,
        *filename: str,
        output_format: Annotated[
            Literal["txt", "json", "github"] | None, Option(name="--format")
        ] = None,
    ) -> int:
        """Lint an XLIFF file and output the errors found.

        The [green]lint:xliff[/green] command lints XLIFF files and writes the errors each holds.

        Content piped to standard input is linted with:  [green]cat filename | <script> lint:xliff -[/green]
        A file with:  [green]<script> lint:xliff filename[/green]
        Every XLIFF file under a directory with:  [green]<script> lint:xliff dirname[/green]
        [green]--format[/green] picks how the result is written:  [green]<script> lint:xliff dirname --format=json[/green]

        Args:
            io: Where the command writes.
            filename: A file, a directory or "-" for reading from standard input
            output_format: The output format ("txt", "json", "github"); "github" when run in
                GitHub Actions, "txt" otherwise

        Raises:
            InvalidArgumentError: If no file is named, or one named cannot be read.
        """  # noqa: E501 -- the help shows each command line whole, as it is typed
        chosen = output_format or ("github" if "GITHUB_ACTIONS" in os.environ else "txt")
        if filename == ("-",):
            return _display(io, chosen, [self._validate(sys.stdin.read())])
        if not filename:
            raise InvalidArgumentError("Please provide a filename or pipe file content to STDIN.")
        checked: list[_Checked] = []
        for name in filename:
            if not os.access(name, os.R_OK):
                raise InvalidArgumentError(f'File or directory "{name}" is not readable.')
            checked.extend(self._validate(file.read_bytes(), str(file)) for file in _files(name))
        return _display(io, chosen, checked)

    def _validate(self, content: str | bytes, file: str | None = None) -> _Checked:
        """Return the errors of ``content``, read from ``file`` when it has a name."""
        if not content.strip():
            return {"file": file, "valid": True, "messages": []}
        try:
            document = parse_document(content)
        except InvalidResourceError as error:
            return {"file": file, "valid": False, "messages": [_syntax_error(error)]}
        errors: list[_Error] = []
        if file is not None:
            mismatch = self._file_name_mismatch(document, Path(file).name)
            if mismatch is not None:
                errors.append({"line": -1, "column": -1, "message": mismatch})
        try:
            found = validate_schema(document)
        except InvalidArgumentError as error:
            found = [{"line": -1, "column": -1, "message": str(error)}]
        errors.extend(
            {"line": int(one["line"]), "column": int(one["column"]), "message": str(one["message"])}
            for one in found
        )
        return {"file": file, "valid": not errors, "messages": errors}

    def _file_name_mismatch(self, document: Element, name: str) -> str | None:
        """Return why ``name`` does not carry the document's target language, if it does not."""
        version_2 = _local_name(document.tag) == "xliff" and document.get("version", "").startswith(
            "2."
        )
        target_language = _target_language(document, version_2=version_2)
        if target_language is None:
            return None
        # The target language is matched whatever its case, as XLIFF defines it, and with
        # either a dash or an underscore between its parts.
        locale = f"({re.escape(target_language)}|{re.escape(target_language.replace('-', '_'))})"
        pattern = (
            rf"^.*\.(?i:{locale})\.(?:xlf|xliff)"
            if self._require_strict_file_names
            else rf"^(?:.*\.(?i:{locale})|(?i:{locale})\..*)\.(?:xlf|xliff)"
        )
        if re.match(pattern, name):
            return None
        attribute = "trgLang" if version_2 else "target-language"
        return (
            f'There is a mismatch between the language included in the file name ("{name}") and '
            f'the "{target_language}" value used in the "{attribute}" attribute of the file.'
        )


def _target_language(document: Element, *, version_2: bool) -> str | None:
    if version_2:
        return document.get("trgLang") or None
    file = next((one for one in document.iter() if _local_name(one.tag) == "file"), None)
    return None if file is None else file.get("target-language") or None


def _local_name(tag: str) -> str:
    return tag.rpartition("}")[2]


def _syntax_error(error: InvalidResourceError) -> _Error:
    """Return where ``error`` stopped the parser, and why; a refused document type has no place."""
    cause = error.__cause__
    if isinstance(cause, ExpatError):
        return {
            "line": cause.lineno,
            "column": cause.offset + 1,
            "message": ErrorString(cause.code),
        }
    return {"line": -1, "column": -1, "message": str(error)}


def _files(file_or_directory: str) -> Iterator[Path]:
    """Yield ``file_or_directory`` when it is a file, else the XLIFF files found under it."""
    path = Path(file_or_directory)
    if path.is_file():
        yield path
        return
    # A symbolic link to a directory is never walked into, so one pointing back up the tree
    # cannot make the walk endless — as the translation reader searches.
    for directory, subdirectories, names in path.walk():
        subdirectories.sort()
        yield from (directory / name for name in sorted(names) if Path(name).suffix in _EXTENSIONS)


def _display(io: ConsoleStyle, output_format: str, checked: Sequence[_Checked]) -> int:
    if output_format == "json":
        return _display_json(io, checked)
    return _display_txt(io, checked, github=output_format == "github")


def _display_txt(io: ConsoleStyle, checked: Sequence[_Checked], *, github: bool) -> int:
    errored = 0
    for info in checked:
        where = "" if info["file"] is None else f" in {escape(_printable(info['file']))}"
        if info["valid"]:
            if io.is_verbose():
                io.text(f"// [green]OK[/green]{where}")
            continue
        errored += 1
        io.text(f"[white on red] ERROR [/white on red]{where}")
        if github:
            for error in info["messages"]:
                _annotate(io, error, info["file"])
        io.listing(
            escape(
                error["message"]
                if error["line"] == -1
                else f"Line {error['line']}, Column {error['column']}: {error['message']}"
            )
            for error in info["messages"]
        )
    if errored:
        io.warning(
            f"{len(checked) - errored} XLIFF files have valid syntax and {errored} contain errors."
        )
    else:
        io.success(f"All {len(checked)} XLIFF files contain valid syntax.")
    return min(errored, 1)


def _annotate(io: ConsoleStyle, error: _Error, file: str | None) -> None:
    """Write ``error`` as a GitHub Actions annotation; a document-wide error has no line."""
    properties: list[str] = []
    if file is not None:
        properties.append(f"file={_escape_property(_printable(file))}")
    if error["line"] != -1:
        properties.extend(
            (f"line={error['line']}", f"col={error['column']}"),
        )
    head = f"::error {','.join(properties)}" if properties else "::error"
    _write_raw(io, f"{head}::{_escape_data(error['message'])}")


def _escape_data(value: str) -> str:
    return value.replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")


def _escape_property(value: str) -> str:
    return _escape_data(value).replace(":", "%3A").replace(",", "%2C")


def _display_json(io: ConsoleStyle, checked: Sequence[_Checked]) -> int:
    written = [{**info, "file": _printable(info["file"] or "")} for info in checked]
    _write_raw(io, json.dumps(written, indent=4, ensure_ascii=False))
    return min(sum(not info["valid"] for info in checked), 1)


def _printable(name: str) -> str:
    """Return ``name`` with any byte that is not UTF-8 replaced, so it can be written out."""
    return name.encode("utf-8", "surrogateescape").decode("utf-8", "replace")


def _write_raw(io: ConsoleStyle, text: str) -> None:
    # Read by machines: no markup, and a line wrapped at the terminal's width breaks it.
    io.console.print(text, markup=False, highlight=False, emoji=False, soft_wrap=True)
