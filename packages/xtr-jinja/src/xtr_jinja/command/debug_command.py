"""``debug:jinja``: what the environment offers templates, and where it reads them from."""

from __future__ import annotations

import json

# Read at runtime: the console reads the command's signature to inject what it asks for.
from collections.abc import Mapping  # noqa: TC003
from typing import Annotated, Literal, assert_never, final

import jinja2  # noqa: TC002 — read at runtime, as above
from xtr_console import ConsoleStyle, ExitCode, Option, as_command, escape
from xtr_dependency_injection import Autowire, Injected

from xtr_jinja.loader import FilesystemLoader  # noqa: TC001 — read at runtime, as above

from ._environment_entries import EnvironmentEntries, encoded, environment_entries
from ._looked_up_template import LookedUpTemplate
from ._project_paths import ProjectPaths, table_rows

__all__ = ["DebugCommand"]

type Format = Literal["txt", "json"]
"""The formats the command writes: ``txt`` for a person, ``json`` for a tool."""

_DESCRIPTION = (
    "Show the filters, functions, tests and globals of the template environment, "
    "and where templates are loaded from"
)


@as_command("debug:jinja", description=_DESCRIPTION)
@final
class DebugCommand:
    """Shows what the template environment offers, or where one template is read from."""

    __slots__ = ()

    def __call__(  # noqa: PLR0913, PLR0917 — each is a separate service, parameter or option.
        self,
        io: ConsoleStyle,
        environment: Injected[jinja2.Environment],
        loader: Injected[FilesystemLoader],
        project_dir: Annotated[str, Autowire(param="kernel.project_dir")],
        default_path: Annotated[str, Autowire(param="jinja.default_path")],
        bundles: Annotated[Mapping[str, str], Autowire(param="kernel.bundles")],
        name: str | None = None,
        *,
        name_filter: Annotated[str | None, Option(name="--filter")] = None,
        output_format: Annotated[Format, Option(name="--format")] = "txt",
    ) -> int:
        """List the functions, filters, tests and globals, or the files a template name matches.

        The [green]debug:jinja[/green] command lists every function, filter, test and global
        of the template environment, then the directories of every template namespace.

        The files a template name matches, the first being the one loaded:  [green]<script> debug:jinja @shop/page.html.j2[/green]
        Only what has a word in its name:  [green]<script> debug:jinja --filter=date[/green]
        For a tool:  [green]<script> debug:jinja --format=json[/green]

        Args:
            io: Where the command writes.
            environment: The environment templates are rendered through.
            loader: The loader reading templates from the template directories.
            project_dir: The project directory, which directories are shown relative to.
            default_path: The application's template directory.
            bundles: The active bundles, by name.
            name: A template name, to show the files it matches instead.
            name_filter: Show only what has this in its name.
            output_format: The output format ("txt", "json").
        """  # noqa: E501 -- the help shows each command line whole, as it is typed
        paths = ProjectPaths(loader, project_dir)
        if name is not None:
            return _template(io, name, LookedUpTemplate.find(name, loader, paths), output_format)
        entries = environment_entries(environment, name_filter)
        loader_paths = {} if name_filter is not None else paths.of()
        warnings = paths.stray_overrides(default_path, list(bundles))
        match output_format:
            case "txt":
                _general_text(io, entries, loader_paths, warnings)
            case "json":
                _general_json(io, entries, loader_paths, warnings)
            case _:  # pragma: no cover -- exhaustive over the formats
                # A format added without a case fails the type check here.
                assert_never(output_format)
        return ExitCode.SUCCESS


def _template(
    io: ConsoleStyle, name: str, looked_up: LookedUpTemplate | None, output_format: Format
) -> int:
    """Show the files ``name`` matches; fail when it is malformed or matches none."""
    if looked_up is None:
        io.error(
            f'Malformed namespaced template name "{escape(name)}" '
            '(expecting "@namespace/template_name").'
        )
        return ExitCode.FAILURE
    match output_format:
        case "txt":
            _template_text(io, looked_up)
        case "json":
            _write_raw(io, json.dumps(looked_up.described(), ensure_ascii=False))
        case _:  # pragma: no cover -- exhaustive over the formats, as above
            assert_never(output_format)
    return ExitCode.SUCCESS if looked_up.files else ExitCode.FAILURE


def _template_text(io: ConsoleStyle, looked_up: LookedUpTemplate) -> None:
    io.section("Matched File")
    if looked_up.files:
        io.success(escape(looked_up.files[0]))
        if len(looked_up.files) > 1:
            io.section("Overridden Files")
            for file in looked_up.files[1:]:
                io.text(f"* {escape(file)}")
    else:
        _error(io, looked_up.not_found(), looked_up.close_names())
    io.section("Configured Paths")
    if looked_up.loader_paths:
        _table(io, looked_up.loader_paths)
        return
    close_namespaces = looked_up.close_namespaces()
    _error(io, looked_up.unconfigured(), close_namespaces)
    if not close_namespaces and (every := looked_up.paths.of()):
        _table(io, every)


def _general_text(
    io: ConsoleStyle,
    entries: EnvironmentEntries,
    loader_paths: Mapping[str, list[str]],
    warnings: list[str],
) -> None:
    sections = (
        ("Functions", [f"{name}{_takes(taken)}" for name, taken in entries.functions.items()]),
        (
            "Filters",
            [
                f"{name}{_takes(taken, beyond_value=True)}"
                for name, taken in entries.filters.items()
            ],
        ),
        ("Tests", entries.tests),
        ("Globals", [f"{name} = {_shown(value)}" for name, value in entries.variables.items()]),
    )
    for title, items in sections:
        if items:
            io.section(title)
            io.listing(escape(item) for item in items)
    if loader_paths:
        io.section("Loader Paths")
        _table(io, loader_paths)
    for warning in warnings:
        io.warning(escape(warning))


def _general_json(
    io: ConsoleStyle,
    entries: EnvironmentEntries,
    loader_paths: Mapping[str, list[str]],
    warnings: list[str],
) -> None:
    described: dict[str, object] = {}
    if entries.functions:
        described["functions"] = entries.functions
    if entries.filters:
        described["filters"] = entries.filters
    if entries.tests:
        described["tests"] = entries.tests
    if entries.variables:
        described["globals"] = {
            name: value if encoded(value) is not None else _shown(value)
            for name, value in entries.variables.items()
        }
    if loader_paths:
        described["loader_paths"] = loader_paths
    if warnings:
        described["warnings"] = warnings
    _write_raw(io, json.dumps(described, indent=4, ensure_ascii=False))


def _takes(taken: list[str] | None, *, beyond_value: bool = False) -> str:
    """Return what a callable takes, in parentheses; a filter taking nothing more shows none."""
    if taken is None:
        return "(unknown?)"
    if beyond_value and not taken:
        return ""
    return f"({', '.join(taken)})"


def _shown(value: object) -> str:
    """Return ``value`` as JSON cut to 50 characters, or the class of an object JSON cannot hold."""
    text = encoded(value)
    if text is None:
        return f"object({type(value).__module__}.{type(value).__qualname__})"
    return text[:50]


def _error(io: ConsoleStyle, message: str, alternatives: list[str]) -> None:
    match alternatives:
        case []:
            io.error(escape(message))
        case [alternative]:
            io.error(escape(f"{message}\n\nDid you mean this?\n    {alternative}"))
        case _:
            listed = "\n    ".join(alternatives)
            io.error(escape(f"{message}\n\nDid you mean one of these?\n    {listed}"))


def _table(io: ConsoleStyle, loader_paths: Mapping[str, list[str]]) -> None:
    rows = table_rows(loader_paths)
    io.table(("Namespace", "Paths"), [(escape(label), escape(path)) for label, path in rows])


def _write_raw(io: ConsoleStyle, text: str) -> None:
    # Read by machines: no markup, and a line wrapped at the terminal's width breaks it.
    io.console.print(text, markup=False, highlight=False, emoji=False, soft_wrap=True)
