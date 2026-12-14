"""What an environment offers templates, described as ``debug:jinja`` shows it."""

from __future__ import annotations

import enum
import inspect
import json
from dataclasses import dataclass
from typing import TYPE_CHECKING, cast, final

if TYPE_CHECKING:
    from collections.abc import Callable

    import jinja2

__all__ = ["EnvironmentEntries", "encoded", "environment_entries"]

type Parameters = list[str] | None
"""What a template passes a callable, each parameter as declared; ``None`` when unreadable."""


@final
@dataclass(frozen=True, slots=True)
class EnvironmentEntries:
    """The functions, filters, tests and variables of an environment, each kind by name."""

    functions: dict[str, Parameters]
    filters: dict[str, Parameters]
    tests: list[str]
    variables: dict[str, object]


def environment_entries(
    environment: jinja2.Environment, name_filter: str | None
) -> EnvironmentEntries:
    """Describe what ``environment`` offers, sorted by name; only names holding ``name_filter``.

    A function is a variable a template calls: the engine keeps both in one table, and every
    callable there is described as a function.
    """
    # The engine types its tables by its own entries; any callable is a filter or a test.
    filters = cast("dict[str, Callable[..., object]]", environment.filters)
    variables = cast("dict[str, object]", environment.globals)
    kept = sorted(name for name in variables if name_filter is None or name_filter in name)
    functions: dict[str, Parameters] = {}
    for name in kept:
        value = variables[name]
        if callable(value):
            functions[name] = _parameters(value, applied_to_value=False)
    return EnvironmentEntries(
        functions=functions,
        filters={
            name: _parameters(filters[name], applied_to_value=True)
            for name in sorted(filters)
            if name_filter is None or name_filter in name
        },
        tests=sorted(
            name for name in environment.tests if name_filter is None or name_filter in name
        ),
        variables={name: variables[name] for name in kept if name not in functions},
    )


def encoded(value: object) -> str | None:
    """Return ``value`` as JSON, or ``None`` when it is an object JSON cannot hold."""
    try:
        return json.dumps(value, ensure_ascii=False)
    except TypeError, ValueError:
        return None


def _parameters(function: Callable[..., object], *, applied_to_value: bool) -> Parameters:
    """Return what a template passes ``function``, or ``None`` when its signature is unreadable.

    What the engine passes on its own is left out: the context or environment the callable
    asks for first, and — for a filter or a test — the value it is applied to.
    """
    try:
        signature = inspect.signature(function)
    except TypeError, ValueError:
        return None
    skipped = int(_asks_the_engine(function)) + int(applied_to_value)
    return [
        str(parameter.replace(annotation=inspect.Parameter.empty))
        for parameter in list(signature.parameters.values())[skipped:]
    ]


def _asks_the_engine(function: Callable[..., object]) -> bool:
    """Return whether ``function`` asks for the context or the environment first.

    ``jinja2.pass_context``, ``pass_eval_context`` and ``pass_environment`` record it as the
    ``jinja_pass_arg`` attribute, which the engine has no public function to read back.
    """
    return isinstance(cast("object", getattr(function, "jinja_pass_arg", None)), enum.Enum)
