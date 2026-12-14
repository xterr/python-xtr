from __future__ import annotations

from typing import TYPE_CHECKING, cast

import jinja2

from xtr_jinja.command._environment_entries import encoded, environment_entries

if TYPE_CHECKING:
    from collections.abc import Callable

    from jinja2.runtime import Context


@jinja2.pass_context
def _greet(context: Context, name: str, *, polite: bool = True) -> str:
    del context
    return f"{'Dear ' if polite else ''}{name}"


@jinja2.pass_environment
def _wrap(environment: jinja2.Environment, value: str, width: int = 10) -> str:
    del environment
    return value[:width]


def _environment() -> jinja2.Environment:
    environment = jinja2.Environment(autoescape=True)
    # The engine types its tables by its own entries; any callable is a filter or a function.
    cast("dict[str, object]", environment.globals).update({"greet": _greet, "site": "Bookshop"})
    cast("dict[str, Callable[..., object]]", environment.filters)["wrap"] = _wrap
    return environment


def test_a_function_asking_for_the_context_is_described_without_it() -> None:
    assert environment_entries(_environment(), None).functions["greet"] == ["name", "polite=True"]


def test_a_filter_is_described_without_the_environment_and_the_value() -> None:
    assert environment_entries(_environment(), None).filters["wrap"] == ["width=10"]


def test_a_callable_without_a_readable_signature_is_described_as_unknown() -> None:
    assert environment_entries(_environment(), None).functions["range"] is None


def test_a_variable_that_is_not_called_is_a_global() -> None:
    entries = environment_entries(_environment(), None)

    assert (entries.variables["site"], "site" in entries.functions) == ("Bookshop", False)


def test_the_filter_keeps_only_names_holding_it_in_every_kind() -> None:
    environment = _environment()
    cast("dict[str, object]", environment.globals)["site_name"] = "Bookshop"
    cast("dict[str, Callable[..., object]]", environment.tests)["site_test"] = bool

    entries = environment_entries(environment, "site")

    assert (list(entries.functions), list(entries.filters), entries.tests, entries.variables) == (
        [],
        [],
        ["site_test"],
        {"site": "Bookshop", "site_name": "Bookshop"},
    )


def test_every_kind_is_sorted_by_name() -> None:
    entries = environment_entries(_environment(), None)

    assert entries.tests == sorted(entries.tests)


def test_a_value_json_holds_is_encoded() -> None:
    assert encoded({"a": [1, "é"]}) == '{"a": [1, "é"]}'


def test_an_object_json_cannot_hold_is_not_encoded() -> None:
    assert encoded(object()) is None
