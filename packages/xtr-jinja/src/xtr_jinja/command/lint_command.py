"""``lint:jinja``: template files checked for syntax, and the errors shown where they are."""

from __future__ import annotations

import json
import os
import sys
from typing import TYPE_CHECKING, Annotated, Literal, TypedDict, assert_never, final

import jinja2
from xtr_console import ConsoleStyle, ExitCode, Option, as_command, escape
from xtr_dependency_injection import Autowire, Injected

# Read at runtime: the console reads the command's signature to inject what it asks for.
from xtr_jinja.bundle.jinja_config import JinjaConfig  # noqa: TC001
from xtr_jinja.loader import FilesystemLoader  # noqa: TC001 — read at runtime, as above

from ._template_files import TemplateFiles

if TYPE_CHECKING:
    from pathlib import Path

__all__ = ["LintCommand"]

type Format = Literal["txt", "json", "github"]
"""The formats the command writes: ``txt`` for a person, ``json`` for a tool, ``github`` for CI."""

_STANDARD_INPUT = "Standard Input"


class _Checked(TypedDict):
    file: str
    source: str
    error: jinja2.TemplateSyntaxError | None


@as_command("lint:jinja", description="Lint templates and output the errors found")
@final
class LintCommand:
    """Lints templates and reports the syntax errors they hold."""

    __slots__ = ()

    def __call__(  # noqa: PLR0913 — each is a separate service, parameter or option.
        self,
        io: ConsoleStyle,
        *filename: str,
        environment: Injected[jinja2.Environment],
        loader: Injected[FilesystemLoader],
        config: Injected[JinjaConfig],
        project_dir: Annotated[str, Autowire(param="kernel.project_dir")],
        output_format: Annotated[Format | None, Option(name="--format")] = None,
        excludes: list[str] | None = None,
    ) -> int:
        """Lint a template and output the errors found.

        The [green]lint:jinja[/green] command lints templates and writes the first syntax error
        each holds. Without a file, it lints every template directory of every namespace.

        Content piped to standard input with:  [green]cat filename | <script> lint:jinja -[/green]
        A file with:  [green]<script> lint:jinja filename[/green]
        Every template under a directory with:  [green]<script> lint:jinja dirname[/green]
        Every template of a namespace with:  [green]<script> lint:jinja @shop[/green]
        [green]--format[/green] picks how the result is written:  [green]<script> lint:jinja dirname --format=json[/green]

        Args:
            io: Where the command writes.
            filename: A file, a directory, a namespace ("@shop", "@shop/sub") or "-" for
                reading from standard input
            environment: The environment the templates are compiled by.
            loader: The loader whose namespaces name directories.
            config: The template configuration, naming which files are templates.
            project_dir: The project directory, which relative template directories are in.
            output_format: The output format ("txt", "json", "github"); "github" when run in GitHub Actions, "txt" otherwise
            excludes: Directories left out of a directory linted.
        """  # noqa: E501 -- the help shows each command line whole, as it is typed
        chosen = output_format or ("github" if "GITHUB_ACTIONS" in os.environ else "txt")
        if filename == ("-",):
            return _display(io, chosen, [_validate(environment, sys.stdin.read(), _STANDARD_INPUT)])
        files = TemplateFiles(loader, project_dir, config.file_name_pattern, excludes or ())
        for name in filename:
            refusal = files.refusal(name)
            if refusal is not None:
                io.error(escape(refusal))
                return ExitCode.FAILURE
        found = files.named(filename) if filename else files.every()
        return _display(io, chosen, [_validate_file(environment, file) for file in found])


def _validate_file(environment: jinja2.Environment, file: Path) -> _Checked:
    """Compile the template ``file`` holds; a file that is not UTF-8 is one more invalid file.

    The decoding error is reported at the line of the first byte that is not UTF-8, so the
    rest of the files are still linted and a tool reading the JSON still gets every one.
    """
    try:
        source = file.read_text(encoding="utf-8")
    except UnicodeDecodeError as error:
        # The whole file was decoded at once, so the error's offset is the file's.
        line = error.object.count(b"\n", 0, error.start) + 1
        undecodable = jinja2.TemplateSyntaxError(f"The file is not valid UTF-8: {error}", line)
        shown = error.object.decode("utf-8", errors="replace")
        return {"file": str(file), "source": shown, "error": undecodable}
    return _validate(environment, source, str(file))


def _validate(environment: jinja2.Environment, source: str, file: str) -> _Checked:
    """Compile ``source``, read from ``file``; nothing is rendered, and nothing is cached."""
    try:
        _ = environment.compile(source, filename=file)
    except jinja2.TemplateSyntaxError as error:
        return {"file": file, "source": source, "error": error}
    return {"file": file, "source": source, "error": None}


def _display(io: ConsoleStyle, output_format: Format, checked: list[_Checked]) -> int:
    match output_format:
        case "txt":
            _display_txt(io, checked, annotated=False)
        case "github":
            _display_txt(io, checked, annotated=True)
        case "json":
            _write_raw(
                io, json.dumps([_described(one) for one in checked], indent=4, ensure_ascii=False)
            )
        case _:  # pragma: no cover -- exhaustive over the formats
            # A format added without a case fails the type check here.
            assert_never(output_format)
    return min(sum(one["error"] is not None for one in checked), 1)


def _display_txt(io: ConsoleStyle, checked: list[_Checked], *, annotated: bool) -> None:
    errored = 0
    for one in checked:
        error = one["error"]
        if error is None:
            if io.is_verbose():
                io.text(f"// [green]OK[/green] in {escape(one['file'])}")
            continue
        errored += 1
        if annotated:
            _annotate(io, one["file"], error)
        _show_error(io, one, error)
    if errored:
        io.warning(
            f"{len(checked) - errored} template files have valid syntax and {errored} contain "
            "errors."
        )
    else:
        io.success(f"All {len(checked)} template files contain valid syntax.")


def _show_error(io: ConsoleStyle, one: _Checked, error: jinja2.TemplateSyntaxError) -> None:
    """Write where ``error`` is in the file, the lines around it, and what it is."""
    line = error.lineno
    io.text(f"[white on red] ERROR [/white on red] in {escape(one['file'])} (line {line})")
    message = f"[white on red] >> {escape(_message(error))}[/white on red] "
    lines = one["source"].split("\n")
    if not 1 <= line <= len(lines):
        # An extension may raise an error pointing at no line of the template: nothing to show.
        io.text(message)
        return
    for number in range(max(1, line - 2), min(len(lines), line + 2) + 1):
        marker = "[white on red] >> [/white on red]" if number == line else "    "
        io.text(f"{marker} {number:<6} {escape(lines[number - 1])}")
        if number == line:
            io.text(message)


def _described(one: _Checked) -> dict[str, object]:
    error = one["error"]
    if error is None:
        return {"file": one["file"], "valid": True}
    return {"file": one["file"], "line": error.lineno, "valid": False, "message": _message(error)}


def _message(error: jinja2.TemplateSyntaxError) -> str:
    return error.message or str(error)


def _annotate(io: ConsoleStyle, file: str, error: jinja2.TemplateSyntaxError) -> None:
    """Write ``error`` as a GitHub Actions annotation; one with no line is the file's."""
    properties = [f"file={_escape_property(file)}"]
    if error.lineno > 0:
        properties.append(f"line={error.lineno}")
    _write_raw(io, f"::error {','.join(properties)}::{_escape_data(_message(error))}")


def _escape_data(value: str) -> str:
    return value.replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")


def _escape_property(value: str) -> str:
    return _escape_data(value).replace(":", "%3A").replace(",", "%2C")


def _write_raw(io: ConsoleStyle, text: str) -> None:
    # Read by machines: no markup, and a line wrapped at the terminal's width breaks it.
    io.console.print(text, markup=False, highlight=False, emoji=False, soft_wrap=True)
