from __future__ import annotations

import asyncio
import inspect
from typing import TYPE_CHECKING, cast

import jinja2
import pytest

from xtr_jinja.decorator import as_jinja_filter, as_jinja_function, as_jinja_test
from xtr_jinja.exception import LogicError
from xtr_jinja.extension import AttributeExtension, ExtensionInterface

if TYPE_CHECKING:
    from collections.abc import Callable

    from jinja2.runtime import Context

pytestmark = pytest.mark.anyio


class _Formatter:
    def __init__(self, suffix: str = "") -> None:
        self.suffix: str = suffix

    @as_jinja_filter(name="shout")
    def upper(self, value: str) -> str:
        return value.upper() + self.suffix

    @as_jinja_filter
    def whisper(self, value: str) -> str:
        return value.lower()

    @as_jinja_function
    def greet(self, name: str) -> str:
        return f"Hello {name}"

    @as_jinja_test
    def odd(self, value: int) -> bool:
        return value % 2 == 1

    def plain(self, value: str) -> str:
        return value


class _Louder(_Formatter):
    pass


class _Aware:
    @as_jinja_filter(needs_context=True)
    def greeting(self, context: Context, value: str) -> str:
        return f"{context.get('salutation')} {value}"

    @as_jinja_function(needs_environment=True)
    def environment_name(self, environment: jinja2.Environment) -> str:
        return type(environment).__name__

    @as_jinja_test(needs_context=True)
    def expected(self, context: Context, value: int) -> bool:
        return f"{context.get('expected')}" == str(value)


class _Html:
    @as_jinja_filter(is_safe=True)
    def bold(self, value: str) -> str:
        return f"<b>{value}</b>"

    @as_jinja_filter
    def raw_bold(self, value: str) -> str:
        return f"<b>{value}</b>"


class _Remote:
    @as_jinja_filter
    async def fetch(self, value: str) -> str:
        await asyncio.sleep(0)
        return value.upper()

    @as_jinja_function(is_safe=True)
    async def badge(self, label: str) -> str:
        await asyncio.sleep(0)
        return f"<i>{label}</i>"

    @as_jinja_filter(needs_context=True)
    async def personal(self, context: Context, value: str) -> str:
        await asyncio.sleep(0)
        return f"{context.get('salutation')} {value}"

    @as_jinja_test
    async def remote_odd(self, value: int) -> bool:
        await asyncio.sleep(0)
        return value % 2 == 1


class _Duplicate:
    @as_jinja_filter(name="shout")
    def first(self, value: str) -> str:
        return value

    @as_jinja_filter(name="shout")
    def second(self, value: str) -> str:
        return value


class _Overlapping:
    @as_jinja_filter(name="odd")
    def odd_filter(self, value: int) -> str:
        return "odd" if value % 2 else "even"

    @as_jinja_test(name="odd")
    def odd_test(self, value: int) -> bool:
        return value % 2 == 1


class _Static:
    @staticmethod
    @as_jinja_filter
    def static_shout(value: str) -> str:
        return value.upper()


class _Guarded:
    @property
    def exploding(self) -> str:
        raise AssertionError("a property of the service was read")

    @as_jinja_filter
    def shout(self, value: str) -> str:
        return value.upper()


async def _render(extension: ExtensionInterface, source: str, **variables: object) -> str:
    environment = jinja2.Environment(enable_async=True, autoescape=True)
    # The engine types its tables by its own entries; any callable is one, and an async test
    # returns the awaitable of its truth value.
    cast("dict[str, Callable[..., object]]", environment.filters).update(extension.get_filters())
    cast("dict[str, object]", environment.globals).update(extension.get_functions())
    cast("dict[str, Callable[..., object]]", environment.tests).update(extension.get_tests())
    return await environment.from_string(source).render_async(**variables)


async def test_a_declared_filter_renders_under_the_name_it_declares() -> None:
    assert await _render(AttributeExtension(_Formatter()), "{{ 'a'|shout }}") == "A"


async def test_a_declared_filter_is_called_on_the_service_it_was_built_from() -> None:
    assert await _render(AttributeExtension(_Formatter("?")), "{{ 'a'|shout }}") == "A?"


async def test_a_filter_is_named_after_its_method_by_default() -> None:
    assert await _render(AttributeExtension(_Formatter()), "{{ 'A'|whisper }}") == "a"


async def test_a_declared_function_is_callable_from_a_template() -> None:
    assert await _render(AttributeExtension(_Formatter()), "{{ greet('Ana') }}") == "Hello Ana"


async def test_a_declared_test_is_usable_from_a_template() -> None:
    assert await _render(AttributeExtension(_Formatter()), "{{ 3 is odd }}") == "True"


def test_undecorated_methods_are_not_exposed() -> None:
    assert sorted(AttributeExtension(_Formatter()).get_filters()) == ["shout", "whisper"]


async def test_a_filter_needing_the_context_receives_it() -> None:
    rendered = await _render(AttributeExtension(_Aware()), "{{ 'Ana'|greeting }}", salutation="Hi")

    assert rendered == "Hi Ana"


async def test_a_function_needing_the_environment_receives_it() -> None:
    rendered = await _render(AttributeExtension(_Aware()), "{{ environment_name() }}")

    assert rendered == "Environment"


async def test_a_test_needing_the_context_receives_it() -> None:
    rendered = await _render(AttributeExtension(_Aware()), "{{ 3 is expected }}", expected=3)

    assert rendered == "True"


async def test_a_safe_filter_is_not_escaped_in_an_autoescaped_environment() -> None:
    assert await _render(AttributeExtension(_Html()), "{{ 'x'|bold }}") == "<b>x</b>"


async def test_a_filter_not_declared_safe_is_escaped_in_an_autoescaped_environment() -> None:
    rendered = await _render(AttributeExtension(_Html()), "{{ 'x'|raw_bold }}")

    assert rendered == "&lt;b&gt;x&lt;/b&gt;"


async def test_an_async_filter_renders_in_an_async_environment() -> None:
    assert await _render(AttributeExtension(_Remote()), "{{ 'a'|fetch }}") == "A"


async def test_an_async_safe_function_is_awaited_before_its_result_is_marked_safe() -> None:
    assert await _render(AttributeExtension(_Remote()), "{{ badge('new') }}") == "<i>new</i>"


async def test_an_async_filter_needing_the_context_receives_it() -> None:
    rendered = await _render(AttributeExtension(_Remote()), "{{ 'Ana'|personal }}", salutation="Yo")

    assert rendered == "Yo Ana"


async def test_an_async_test_is_awaited() -> None:
    assert await _render(AttributeExtension(_Remote()), "{{ 2 is remote_odd }}") == "False"


def test_a_wrapped_callable_keeps_the_signature_of_its_method() -> None:
    greeting = AttributeExtension(_Aware()).get_filters()["greeting"]

    assert list(inspect.signature(greeting).parameters) == ["context", "value"]


def test_two_methods_declaring_the_same_filter_are_refused() -> None:
    with pytest.raises(LogicError) as refused:
        _ = AttributeExtension(_Duplicate())

    message = str(refused.value)
    assert "_Duplicate.first()" in message
    assert "_Duplicate.second()" in message


async def test_the_same_name_may_be_a_filter_and_a_test() -> None:
    rendered = await _render(AttributeExtension(_Overlapping()), "{{ 3|odd }} {{ 3 is odd }}")

    assert rendered == "odd True"


async def test_a_subclass_exposes_what_it_inherits() -> None:
    assert await _render(AttributeExtension(_Louder()), "{{ 'a'|shout }}") == "A"


async def test_a_static_method_is_exposed() -> None:
    assert await _render(AttributeExtension(_Static()), "{{ 'a'|static_shout }}") == "A"


def test_building_it_reads_no_property_of_the_service() -> None:
    assert list(AttributeExtension(_Guarded()).get_filters()) == ["shout"]


def test_it_reads_as_the_service_it_was_built_from() -> None:
    assert repr(AttributeExtension(_Formatter())) == "AttributeExtension(_Formatter)"
