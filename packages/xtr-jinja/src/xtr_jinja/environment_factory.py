"""Building the template environment from its options, its loader and its extensions."""

from __future__ import annotations

import enum
import inspect
from types import FunctionType, MethodType
from typing import TYPE_CHECKING, cast, final

import jinja2
import jinja2.ext
from jinja2.utils import import_string

from .cache import SaltedFileSystemBytecodeCache, environment_salt
from .exception import LogicError
from .extension.stopwatch_tag import STOPWATCH_ATTRIBUTE

if TYPE_CHECKING:
    from collections.abc import Callable, Mapping, MutableMapping, Sequence

    from jinja2.compiler import CodeGenerator

    from .environment_options import EnvironmentOptions
    from .extension import ExtensionInterface

__all__ = ["create_environment"]


def create_environment(  # noqa: PLR0913 — every class past the globals is keyword-only
    options: EnvironmentOptions,
    loader: jinja2.BaseLoader,
    extensions: Sequence[ExtensionInterface],
    globals_: Mapping[str, object],
    *,
    environment_class: type[jinja2.Environment] = jinja2.Environment,
    code_generator_class: type[CodeGenerator] | None = None,
    template_class: type[jinja2.Template] | None = None,
) -> jinja2.Environment:
    """Return an environment set up by ``options``, with what ``extensions`` add.

    Every extension is read once, here. Its filters, functions, tests and variables join the
    environment's own — an extension may replace a built-in filter — and its tags are loaded
    after its environment attributes are set, so a tag extension finds the services it needs
    on the environment when it is built. With a ``cache_dir``, compiled templates are kept
    there under keys salted with everything that shapes the code they compile to; nothing
    is written until a template is first compiled.

    The classes given apply to this environment alone, never to the engine's own class.

    Args:
        options: How the environment is set up.
        loader: Where templates are read from.
        extensions: What adds filters, functions, tests, variables, tags and environment
            attributes.
        globals_: The variables every template sees, besides those of the extensions.
        environment_class: The environment class to build.
        code_generator_class: The class templates are compiled with, instead of the
            environment's.
        template_class: The class loaded templates are, instead of the environment's.

    Returns:
        The environment, before any template is loaded.

    Raises:
        LogicError: If two of the extensions — or an extension and ``globals_`` — declare the
            same filter, test, tag or environment attribute, or the same name as a function or
            variable; or if an environment attribute is one the environment already has.
    """
    environment = environment_class(
        loader=loader,
        autoescape=options.autoescape,
        undefined=jinja2.StrictUndefined if options.strict_variables else jinja2.ChainableUndefined,
        trim_blocks=options.trim_blocks,
        lstrip_blocks=options.lstrip_blocks,
        keep_trailing_newline=options.keep_trailing_newline,
        optimized=options.optimized,
        cache_size=options.cache_size,
        auto_reload=options.auto_reload,
        enable_async=options.enable_async,
    )
    # Set on the instance, so the engine's class keeps its own for every other environment.
    if code_generator_class is not None:
        environment.code_generator_class = code_generator_class
    if template_class is not None:
        environment.template_class = template_class
    tags = _tag_extensions(options, extensions)
    _add_callables(environment, extensions, globals_)
    _set_attributes(environment, extensions)
    for tag in tags:
        environment.add_extension(tag)
    # Salted last: a tag extension may add filters as it is built, and the compiler bakes
    # what it reads of every filter and test into the code it writes.
    if options.cache_dir is not None:
        salt = _salt(environment, options, tags)
        environment.bytecode_cache = SaltedFileSystemBytecodeCache(options.cache_dir, salt)
    return environment


@final
class _Table[T]:
    """One of the environment's tables, and who added each name to it."""

    __slots__ = ("_declared_by", "_entries", "_kind")

    def __init__(self, kind: str, entries: MutableMapping[str, T]) -> None:
        self._kind = kind
        self._entries = entries
        self._declared_by: dict[str, str] = {}

    def add(self, owner: str, contributed: Mapping[str, T]) -> None:
        """Add what ``owner`` contributes; a name another owner added is refused."""
        for name, value in contributed.items():
            if name in self._declared_by:
                first = self._declared_by[name]
                raise LogicError(
                    f"{first} and {owner} both declare the jinja {self._kind} {name!r}."
                )
            self._declared_by[name] = owner
            self._entries[name] = value


def _tag_extensions(
    options: EnvironmentOptions, extensions: Sequence[ExtensionInterface]
) -> list[type[jinja2.ext.Extension]]:
    """Return the engine extensions to load, each once, refusing two that claim one tag."""
    offered: list[tuple[str, type[jinja2.ext.Extension]]] = [
        # A dotted name the engine itself would import; it names an extension class.
        (name, cast("type[jinja2.ext.Extension]", import_string(name)))
        for name in options.extensions
    ]
    if options.debug:
        offered.append(("the debug option", jinja2.ext.DebugExtension))
    offered.extend(
        (repr(extension), tag) for extension in extensions for tag in extension.get_tags()
    )
    claimed = _Table[type[jinja2.ext.Extension]]("tag", {})
    loaded: list[type[jinja2.ext.Extension]] = []
    for owner, tag in offered:
        if tag not in loaded:
            claimed.add(owner, dict.fromkeys(sorted(tag.tags), tag))
            loaded.append(tag)
    return loaded


def _add_callables(
    environment: jinja2.Environment,
    extensions: Sequence[ExtensionInterface],
    globals_: Mapping[str, object],
) -> None:
    """Add the extensions' filters, tests, functions and variables, and ``globals_``."""
    # The engine types its tables by its own entries; any callable is a filter or a test.
    filters = _Table("filter", cast("dict[str, Callable[..., object]]", environment.filters))
    tests = _Table("test", cast("dict[str, Callable[..., object]]", environment.tests))
    # A function is a variable a template calls: both share one table.
    variables = _Table("function or variable", cast("dict[str, object]", environment.globals))
    variables.add("the environment's globals", globals_)
    for extension in extensions:
        owner = repr(extension)
        filters.add(owner, extension.get_filters())
        tests.add(owner, extension.get_tests())
        variables.add(owner, extension.get_functions())
        variables.add(owner, extension.get_globals())


def _set_attributes(
    environment: jinja2.Environment, extensions: Sequence[ExtensionInterface]
) -> None:
    """Set the extensions' environment attributes, refusing any the environment already has."""
    declared_by: dict[str, str] = {}
    for extension in extensions:
        owner = repr(extension)
        for name, value in extension.get_environment_attributes().items():
            if hasattr(environment, name):
                first = declared_by.get(name, type(environment).__qualname__)
                raise LogicError(
                    f"{first} and {owner} both declare the jinja environment attribute {name!r}."
                )
            declared_by[name] = owner
            setattr(environment, name, value)


def _salt(
    environment: jinja2.Environment,
    options: EnvironmentOptions,
    tags: Sequence[type[jinja2.ext.Extension]],
) -> str:
    """Return the salt of every setting that changes the code a template compiles to."""
    return environment_salt(
        enable_async=environment.is_async,
        options={
            "trim_blocks": options.trim_blocks,
            "lstrip_blocks": options.lstrip_blocks,
            "keep_trailing_newline": options.keep_trailing_newline,
            "optimized": options.optimized,
            "environment_class": _dotted_name(type(environment)),
            "template_class": _dotted_name(environment.template_class),
            # The stopwatch tag compiles to a timed call only while there is a stopwatch.
            "stopwatch": vars(environment).get(STOPWATCH_ATTRIBUTE) is not None,
        },
        autoescape_id=(
            repr(options.autoescape)
            if isinstance(options.autoescape, bool)
            else _dotted_name(options.autoescape)
        ),
        code_generator=_dotted_name(environment.code_generator_class),
        extensions=[tag.identifier for tag in tags],
        callables=_compiled_callables(environment),
    )


def _compiled_callables(environment: jinja2.Environment) -> list[str]:
    """Describe every filter, test and function by what the compiler reads of it.

    The compiler writes the first argument a filter or test asks for into the code, and in
    an async environment folds a call with constant arguments into its result only when the
    callable is not a coroutine function. A function is called through the render context,
    which reads what it asks for as the template runs; it is described by that too, which
    costs no more than compiling again when it changes.
    """
    # The engine types its tables by its own entries; any callable is a filter or a test.
    filters = cast("dict[str, Callable[..., object]]", environment.filters)
    tests = cast("dict[str, Callable[..., object]]", environment.tests)
    described = [
        f"{kind}:{name}:{_passed_first(function)}:{'async' if _awaits(function) else 'sync'}"
        for kind, table in (("filter", filters), ("test", tests))
        for name, function in table.items()
    ]
    variables = cast("dict[str, object]", environment.globals)
    described.extend(
        f"function:{name}:{_passed_first(value)}"
        for name, value in variables.items()
        if callable(value)
    )
    return described


def _passed_first(function: object) -> str:
    """Return what ``function`` asks to be passed first — ``context``, say — or ``none``.

    ``jinja2.pass_context``, ``pass_eval_context`` and ``pass_environment`` record it as the
    ``jinja_pass_arg`` attribute, and the engine has no public function reading it back, so
    the attribute is read here as the engine reads it.
    """
    passed = cast("object", getattr(function, "jinja_pass_arg", None))
    return passed.name if isinstance(passed, enum.Enum) else "none"


def _awaits(function: object) -> bool:
    """Return whether the compiler treats ``function`` as async, as its optimizer decides it.

    The engine marks its own filters having an async variant with ``jinja_async_variant``.
    """
    variant = cast("object", getattr(function, "jinja_async_variant", False))
    return variant is True or inspect.iscoroutinefunction(function)


def _dotted_name(value: object) -> str:
    """Return where ``value`` is defined — or its class, for an instance — as a dotted name."""
    named = value if isinstance(value, type | FunctionType | MethodType) else type(value)
    return f"{named.__module__}.{named.__qualname__}"
