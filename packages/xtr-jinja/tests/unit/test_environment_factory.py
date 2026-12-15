from __future__ import annotations

import asyncio
import dataclasses
from typing import TYPE_CHECKING, cast, final, override

import jinja2
import jinja2.ext
import pytest
from jinja2 import nodes
from jinja2.compiler import CodeGenerator
from xtr_stopwatch import Stopwatch

from xtr_jinja.cache import SaltedFileSystemBytecodeCache
from xtr_jinja.environment_factory import create_environment
from xtr_jinja.environment_options import EnvironmentOptions
from xtr_jinja.exception import LogicError
from xtr_jinja.extension import AbstractExtension
from xtr_jinja.extension.stopwatch_extension import StopwatchExtension
from xtr_jinja.extension.stopwatch_tag import TEMPLATE_CATEGORY

if TYPE_CHECKING:
    from collections.abc import Callable, Mapping, Sequence
    from pathlib import Path

    from jinja2.parser import Parser
    from jinja2.runtime import Context

    from xtr_jinja.extension import ExtensionInterface

pytestmark = pytest.mark.anyio

_TEMPLATES = {
    "page.html.j2": "{{ value }}",
    "data.json.j2": "{{ value }}",
    "lines.txt.j2": "{% if true %}\n  x\n{% endif %}\n",
    "filtered.html.j2": "{{ x|f }}",
    "constant.html.j2": "{{ 'a'|f }}",
    "timed.html.j2": "{% stopwatch 'list' %}items{% endstopwatch %}",
}


def _create(
    options: EnvironmentOptions | None = None,
    extensions: Sequence[ExtensionInterface] = (),
    globals_: Mapping[str, object] | None = None,
) -> jinja2.Environment:
    return create_environment(
        EnvironmentOptions() if options is None else options,
        jinja2.DictLoader(_TEMPLATES),
        extensions,
        {} if globals_ is None else globals_,
    )


async def _render(environment: jinja2.Environment, source: str, **variables: object) -> str:
    return await environment.from_string(source).render_async(**variables)


def _shout(value: str) -> str:
    return value.upper()


def _greet(name: str) -> str:
    return f"Hello {name}"


def _odd(value: int) -> bool:
    return value % 2 == 1


class _Shouting(AbstractExtension):
    @override
    def get_filters(self) -> Mapping[str, Callable[..., object]]:
        return {"shout": _shout}


class _AlsoShouting(AbstractExtension):
    @override
    def get_filters(self) -> Mapping[str, Callable[..., object]]:
        return {"shout": str.lower}


class _Greeting(AbstractExtension):
    @override
    def get_functions(self) -> Mapping[str, Callable[..., object]]:
        return {"greet": _greet}


class _Odd(AbstractExtension):
    @override
    def get_tests(self) -> Mapping[str, Callable[..., object]]:
        return {"odd": _odd}


class _OddFilter(AbstractExtension):
    @override
    def get_filters(self) -> Mapping[str, Callable[..., object]]:
        return {"odd": _odd}


class _Site(AbstractExtension):
    def __init__(self, name: str = "greet") -> None:
        self.name: str = name

    @override
    def get_globals(self) -> Mapping[str, object]:
        return {self.name: "Bookshop"}


def _plain(value: str) -> str:
    return f"plain {value}"


@jinja2.pass_context
def _contextual(context: Context, value: str) -> str:
    return f"{context.get('who')} {value}"


async def _awaited(value: str) -> str:
    await asyncio.sleep(0)
    return f"awaited {value}"


class _Filtering(AbstractExtension):
    """Adds one filter, ``f``."""

    def __init__(self, function: Callable[..., object]) -> None:
        self.function: Callable[..., object] = function

    @override
    def get_filters(self) -> Mapping[str, Callable[..., object]]:
        return {"f": self.function}


def _filtering(directory: str, function: Callable[..., object]) -> jinja2.Environment:
    return _create(EnvironmentOptions(cache_dir=directory), [_Filtering(function)])


class _Upper(AbstractExtension):
    @override
    def get_filters(self) -> Mapping[str, Callable[..., object]]:
        return {"upper": str.lower}


@final
class _GreetingTag(jinja2.ext.Extension):
    """``{% greeting %}`` writes the environment's ``greeting_text``."""

    tags = {"greeting"}  # noqa: RUF012 — the engine reads the tags from this class attribute

    def __init__(self, environment: jinja2.Environment) -> None:
        super().__init__(environment)
        environment.extend(greeting_text="the tag's own default")

    @override
    def parse(self, parser: Parser) -> nodes.Node:
        lineno = next(parser.stream).lineno
        return nodes.Output([self.call_method("greeting")], lineno=lineno)

    def greeting(self) -> str:
        return cast("str", vars(self.environment)["greeting_text"])


@final
class _TransTag(jinja2.ext.Extension):
    tags = {"trans"}  # noqa: RUF012 — the engine reads the tags from this class attribute


class _Tagging(AbstractExtension):
    def __init__(self, text: str = "Welcome", attribute: str = "greeting_text") -> None:
        self.text: str = text
        self.attribute: str = attribute

    @override
    def get_tags(self) -> Sequence[type[jinja2.ext.Extension]]:
        return (_GreetingTag,)

    @override
    def get_environment_attributes(self) -> Mapping[str, object]:
        return {self.attribute: self.text}


class _Translating(AbstractExtension):
    @override
    def get_tags(self) -> Sequence[type[jinja2.ext.Extension]]:
        return (_TransTag,)


class _Doing(AbstractExtension):
    @override
    def get_tags(self) -> Sequence[type[jinja2.ext.Extension]]:
        return (jinja2.ext.ExprStmtExtension,)


@final
class _Environment(jinja2.Environment):
    pass


@final
class _CodeGenerator(CodeGenerator):
    pass


@final
class _Template(jinja2.Template):
    pass


def _cache_key(environment: jinja2.Environment) -> str:
    cache = environment.bytecode_cache
    assert isinstance(cache, SaltedFileSystemBytecodeCache)
    return cache.get_cache_key("page.html.j2")


# -- the engine's options ---------------------------------------------------------------------


async def test_a_strict_environment_refuses_an_undefined_attribute() -> None:
    environment = _create(EnvironmentOptions(strict_variables=True))

    with pytest.raises(jinja2.UndefinedError):
        _ = await _render(environment, "{{ missing.attr }}")


async def test_a_lenient_environment_renders_an_undefined_attribute_empty() -> None:
    assert await _render(_create(), "{{ missing.attr }}") == ""


def test_templates_compile_to_coroutines_by_default() -> None:
    assert _create().is_async


def test_a_synchronous_environment_is_built_when_asked() -> None:
    environment = _create(EnvironmentOptions(enable_async=False))

    assert environment.get_template("page.html.j2").render(value="x") == "x"


async def test_an_html_template_is_escaped_by_default() -> None:
    template = _create().get_template("page.html.j2")

    assert await template.render_async(value="<b>") == "&lt;b&gt;"


async def test_a_json_template_is_not_escaped_by_default() -> None:
    template = _create().get_template("data.json.j2")

    assert await template.render_async(value="<b>") == "<b>"


async def test_the_whitespace_options_shape_the_output() -> None:
    options = EnvironmentOptions(trim_blocks=True, lstrip_blocks=True, keep_trailing_newline=True)

    rendered = await _create(options).get_template("lines.txt.j2").render_async()

    assert rendered == "  x\n"


@pytest.mark.parametrize(
    ("option", "value", "attribute"),
    [
        ("optimized", False, "optimized"),
        ("auto_reload", False, "auto_reload"),
        ("keep_trailing_newline", True, "keep_trailing_newline"),
    ],
)
def test_an_option_reaches_the_environment(option: str, value: bool, attribute: str) -> None:
    environment = _create(dataclasses.replace(EnvironmentOptions(), **{option: value}))

    assert getattr(environment, attribute) is value


def test_a_cache_size_of_zero_keeps_no_template_in_memory() -> None:
    assert _create(EnvironmentOptions(cache_size=0)).cache is None


async def test_a_configured_engine_extension_is_loaded() -> None:
    environment = _create(EnvironmentOptions(extensions=("jinja2.ext.do",)))

    assert await _render(environment, "{% do items.append(1) %}{{ items }}", items=[]) == "[1]"


async def test_debug_adds_the_debug_tag() -> None:
    rendered = await _render(_create(EnvironmentOptions(debug=True)), "{% debug %}")

    assert "context" in rendered


def test_without_debug_there_is_no_debug_tag() -> None:
    with pytest.raises(jinja2.TemplateSyntaxError):
        _ = _create().from_string("{% debug %}")


# -- the compiled template cache --------------------------------------------------------------


def test_no_compiled_template_is_cached_without_a_cache_directory() -> None:
    assert _create().bytecode_cache is None


def test_a_cache_directory_caches_compiled_templates_there(tmp_path: Path) -> None:
    cache = _create(EnvironmentOptions(cache_dir=str(tmp_path / "jinja"))).bytecode_cache

    assert isinstance(cache, SaltedFileSystemBytecodeCache)
    assert cache.directory == str(tmp_path / "jinja")


def test_building_the_environment_writes_nothing(tmp_path: Path) -> None:
    _ = _create(EnvironmentOptions(cache_dir=str(tmp_path / "jinja")))

    assert not (tmp_path / "jinja").exists()


async def test_environments_differing_in_whitespace_never_load_each_others_templates(
    tmp_path: Path,
) -> None:
    directory = str(tmp_path / "jinja")
    kept = _create(EnvironmentOptions(cache_dir=directory))
    trimmed = _create(EnvironmentOptions(cache_dir=directory, trim_blocks=True))

    first = await kept.get_template("lines.txt.j2").render_async()
    second = await trimmed.get_template("lines.txt.j2").render_async()

    assert (first, second) == ("\n  x\n", "  x\n")


async def test_a_filter_asking_for_the_context_never_runs_code_compiled_without_it(
    tmp_path: Path,
) -> None:
    directory = str(tmp_path / "jinja")
    plain = _filtering(directory, _plain)
    contextual = _filtering(directory, _contextual)

    first = await plain.get_template("filtered.html.j2").render_async(x="a")
    second = await contextual.get_template("filtered.html.j2").render_async(x="a", who="Ana")

    assert (first, second) == ("plain a", "Ana a")


async def test_an_async_filter_never_runs_code_folded_from_a_synchronous_one(
    tmp_path: Path,
) -> None:
    directory = str(tmp_path / "jinja")
    synchronous = _filtering(directory, _plain)
    asynchronous = _filtering(directory, _awaited)

    first = await synchronous.get_template("constant.html.j2").render_async()
    second = await asynchronous.get_template("constant.html.j2").render_async()

    assert (first, second) == ("plain a", "awaited a")


async def test_an_environment_timing_templates_never_runs_code_compiled_untimed(
    tmp_path: Path,
) -> None:
    options = EnvironmentOptions(cache_dir=str(tmp_path / "jinja"))
    stopwatch = Stopwatch()
    stopwatch.open_section()
    untimed = _create(options, [StopwatchExtension(None)])
    timed = _create(options, [StopwatchExtension(stopwatch)])
    _ = await untimed.get_template("timed.html.j2").render_async()

    _ = await timed.get_template("timed.html.j2").render_async()

    assert stopwatch.get_event("list").category == TEMPLATE_CATEGORY


def test_a_function_asking_for_the_context_changes_the_cache_key(tmp_path: Path) -> None:
    options = EnvironmentOptions(cache_dir=str(tmp_path))

    plain = _cache_key(_create(options, globals_={"f": _plain}))
    contextual = _cache_key(_create(options, globals_={"f": _contextual}))

    assert plain != contextual


def test_environments_built_alike_share_their_cache_keys(tmp_path: Path) -> None:
    options = EnvironmentOptions(cache_dir=str(tmp_path))

    assert _cache_key(_create(options)) == _cache_key(_create(options))


@pytest.mark.parametrize(
    "overrides",
    [
        {"enable_async": False},
        {"trim_blocks": True},
        {"lstrip_blocks": True},
        {"keep_trailing_newline": True},
        {"optimized": False},
        {"autoescape": True},
        {"autoescape": False},
        {"extensions": ("jinja2.ext.do",)},
        {"debug": True},
    ],
    ids=str,
)
def test_an_option_changing_compiled_code_changes_the_cache_key(
    tmp_path: Path, overrides: dict[str, object]
) -> None:
    base = EnvironmentOptions(cache_dir=str(tmp_path))
    changed = dataclasses.replace(base, **overrides)

    assert _cache_key(_create(changed)) != _cache_key(_create(base))


@pytest.mark.parametrize(
    "overrides",
    [{"strict_variables": True}, {"auto_reload": False}, {"cache_size": 0}, {"profiling": True}],
    ids=str,
)
def test_an_option_leaving_compiled_code_alone_keeps_the_cache_key(
    tmp_path: Path, overrides: dict[str, object]
) -> None:
    base = EnvironmentOptions(cache_dir=str(tmp_path))
    changed = dataclasses.replace(base, **overrides)

    assert _cache_key(_create(changed)) == _cache_key(_create(base))


def test_a_tag_extension_changes_the_cache_key(tmp_path: Path) -> None:
    options = EnvironmentOptions(cache_dir=str(tmp_path))

    assert _cache_key(_create(options, [_Tagging()])) != _cache_key(_create(options))


def _with_environment_class(options: EnvironmentOptions) -> jinja2.Environment:
    loader = jinja2.DictLoader(_TEMPLATES)
    return create_environment(options, loader, (), {}, environment_class=_Environment)


def _with_code_generator_class(options: EnvironmentOptions) -> jinja2.Environment:
    loader = jinja2.DictLoader(_TEMPLATES)
    return create_environment(options, loader, (), {}, code_generator_class=_CodeGenerator)


def _with_template_class(options: EnvironmentOptions) -> jinja2.Environment:
    return create_environment(
        options, jinja2.DictLoader(_TEMPLATES), (), {}, template_class=_Template
    )


@pytest.mark.parametrize(
    "build",
    [_with_environment_class, _with_code_generator_class, _with_template_class],
    ids=["environment_class", "code_generator_class", "template_class"],
)
def test_a_class_the_engine_compiles_with_changes_the_cache_key(
    tmp_path: Path, build: Callable[[EnvironmentOptions], jinja2.Environment]
) -> None:
    options = EnvironmentOptions(cache_dir=str(tmp_path))

    assert _cache_key(build(options)) != _cache_key(_create(options))


# -- the classes the engine is built with -----------------------------------------------------


def test_the_environment_is_built_from_the_class_given() -> None:
    assert type(_with_environment_class(EnvironmentOptions())) is _Environment


def test_templates_compile_with_the_code_generator_given() -> None:
    environment = _with_code_generator_class(EnvironmentOptions())

    assert environment.code_generator_class is _CodeGenerator


def test_templates_load_as_the_template_class_given() -> None:
    environment = _with_template_class(EnvironmentOptions())

    assert type(environment.from_string("x")) is _Template


def test_the_classes_given_leave_every_other_environment_alone() -> None:
    _ = _with_code_generator_class(EnvironmentOptions())
    _ = _with_template_class(EnvironmentOptions())

    assert (jinja2.Environment.code_generator_class, jinja2.Environment.template_class) == (
        CodeGenerator,
        jinja2.Template,
    )


# -- what the extensions add ------------------------------------------------------------------


async def test_an_extension_filter_is_usable() -> None:
    assert await _render(_create(extensions=[_Shouting()]), "{{ 'a'|shout }}") == "A"


async def test_an_extension_function_is_callable() -> None:
    assert await _render(_create(extensions=[_Greeting()]), "{{ greet('Ana') }}") == "Hello Ana"


async def test_an_extension_test_is_usable() -> None:
    assert await _render(_create(extensions=[_Odd()]), "{{ 3 is odd }}") == "True"


async def test_an_extension_global_is_visible() -> None:
    assert await _render(_create(extensions=[_Site("site")]), "{{ site }}") == "Bookshop"


async def test_the_globals_given_are_visible() -> None:
    assert await _render(_create(globals_={"shop": "Bookshop"}), "{{ shop }}") == "Bookshop"


async def test_an_extension_may_replace_a_built_in_filter() -> None:
    assert await _render(_create(extensions=[_Upper()]), "{{ 'A'|upper }}") == "a"


async def test_a_filter_and_a_test_may_share_a_name() -> None:
    environment = _create(extensions=[_OddFilter(), _Odd()])

    assert await _render(environment, "{{ 3|odd }} {{ 3 is odd }}") == "True True"


async def test_an_extension_tag_is_usable() -> None:
    assert await _render(_create(extensions=[_Tagging()]), "{% greeting %}") == "Welcome"


async def test_environment_attributes_are_set_before_the_tags_are_built() -> None:
    environment = _create(extensions=[_Tagging("Welcome back")])

    assert await _render(environment, "{% greeting %}") == "Welcome back"


async def test_a_tag_offered_twice_is_loaded_once() -> None:
    environment = _create(EnvironmentOptions(extensions=("jinja2.ext.do",)), [_Doing()])

    assert await _render(environment, "{% do items.append(1) %}{{ items }}", items=[]) == "[1]"


# -- names two contributors declare -----------------------------------------------------------


def test_two_extensions_declaring_one_filter_are_refused() -> None:
    with pytest.raises(LogicError, match=r"_Shouting and _AlsoShouting .* 'shout'"):
        _ = _create(extensions=[_Shouting(), _AlsoShouting()])


def test_two_extensions_declaring_one_test_are_refused() -> None:
    with pytest.raises(LogicError, match=r"_Odd and _Odd .* 'odd'"):
        _ = _create(extensions=[_Odd(), _Odd()])


def test_a_function_and_a_global_of_one_name_are_refused() -> None:
    with pytest.raises(LogicError, match=r"_Greeting and _Site .* 'greet'"):
        _ = _create(extensions=[_Greeting(), _Site("greet")])


def test_an_extension_global_named_like_a_given_global_is_refused() -> None:
    with pytest.raises(LogicError, match=r"_Site .* 'shop'"):
        _ = _create(extensions=[_Site("shop")], globals_={"shop": "Bookshop"})


def test_two_extensions_setting_one_environment_attribute_are_refused() -> None:
    with pytest.raises(LogicError, match=r"_Tagging and _Tagging .* 'greeting_text'"):
        _ = _create(extensions=[_Tagging("a"), _Tagging("b")])


def test_an_environment_attribute_the_environment_already_has_is_refused() -> None:
    with pytest.raises(LogicError, match=r"Environment and _Tagging .* 'filters'"):
        _ = _create(extensions=[_Tagging(attribute="filters")])


def test_two_tag_extensions_declaring_one_tag_are_refused() -> None:
    with pytest.raises(LogicError, match=r"jinja2\.ext\.i18n and _Translating .* 'trans'"):
        _ = _create(EnvironmentOptions(extensions=("jinja2.ext.i18n",)), [_Translating()])
