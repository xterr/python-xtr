"""How the template environment is set up."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import final

from .file_extension_escaping_strategy import FileExtensionEscapingStrategy

__all__ = ["EnvironmentOptions"]


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class EnvironmentOptions:
    """The settings :func:`~xtr_jinja.create_environment` builds an environment with.

    The defaults are the engine's own, except that templates compile to coroutines and
    escaping follows each template's file name.

    Attributes:
        debug: Whether the application runs in debug mode; adds the ``{% debug %}`` tag, which
            writes out the context and the filters and tests available.
        strict_variables: Whether a name or attribute a template reads and nobody defined is
            an error; otherwise it renders empty, attributes of it included.
        auto_reload: Whether a template is compiled again when its file changes.
        autoescape: Whether output is HTML-escaped: one answer for every template, or a
            function of the template's name answering for each.
        cache_dir: Where compiled templates are kept between runs; ``None`` keeps none.
        optimized: Whether the compiler folds what it can work out ahead of rendering.
        trim_blocks: Whether the first newline after a block tag is removed.
        lstrip_blocks: Whether the spaces and tabs before a block tag on its line are removed.
        keep_trailing_newline: Whether a template's final newline is kept.
        cache_size: How many compiled templates are kept in memory; ``0`` keeps none, a
            negative size keeps them all.
        extensions: The dotted names of engine extensions to load, such as
            ``"jinja2.ext.do"``.
        enable_async: Whether templates compile to coroutines, so a filter, function or
            attribute returning an awaitable is awaited for the template.
        profiling: Whether the environment is built with the profiling hooks; read by whoever
            picks the classes the environment is built from, not by the environment itself.
    """

    debug: bool = False
    strict_variables: bool = False
    auto_reload: bool = True
    autoescape: bool | Callable[[str | None], bool] = FileExtensionEscapingStrategy.guess
    cache_dir: str | None = None
    optimized: bool = True
    trim_blocks: bool = False
    lstrip_blocks: bool = False
    keep_trailing_newline: bool = False
    cache_size: int = 400
    extensions: tuple[str, ...] = ()
    enable_async: bool = True
    profiling: bool = False
