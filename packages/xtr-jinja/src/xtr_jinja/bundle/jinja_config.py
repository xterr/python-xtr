"""Configuration for :class:`~xtr_jinja.bundle.jinja_bundle.JinjaBundle`."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import cast, final

from xtr_jinja.exception import LogicError

__all__ = ["JinjaConfig"]


@final
@dataclass(frozen=True, slots=True)
class JinjaConfig:
    """What an application may change about rendering templates.

    Attributes:
        default_path: The application's templates directory. A name without a namespace is
            looked up there last; ``bundles/<bundle name>/`` in it holds the copies
            overriding that bundle's templates.
        paths: More template directories, each mapped to the namespace it serves —
            ``None`` for names without one, searched before ``default_path``. A relative
            directory is the project directory's.
        globals: The variables every template sees, by name, besides ``app``.
        autoescape_service: A service class whose method ``autoescape_service_method``
            decides from a template's name whether its output is HTML-escaped; without one,
            the template's file extension decides.
        autoescape_service_method: The method of ``autoescape_service`` that decides.
        cache: Where compiled templates are kept between runs: ``True`` for ``jinja`` in the
            kernel's cache directory, a directory of its own, or ``False`` to keep none.
        debug: Whether templates are rendered in debug mode, which adds the ``{% debug %}``
            tag; the kernel's debug mode when ``None``.
        strict_variables: Whether reading a variable nobody defined is an error; follows
            ``debug`` when ``None``.
        auto_reload: Whether a template is compiled again once its file changes; follows
            ``debug`` when ``None``.
        optimized: Whether the compiler folds what it can work out ahead of rendering.
        file_name_pattern: The file names the commands take for templates.
        trim_blocks: Whether the first newline after a block tag is removed.
        lstrip_blocks: Whether the spaces and tabs before a block tag on its line are removed.
        keep_trailing_newline: Whether a template's final newline is kept.
        cache_size: How many compiled templates are kept in memory; ``0`` keeps none, a
            negative size keeps them all.
        extensions: The dotted names of engine extensions to load, such as
            ``"jinja2.ext.do"``.

    Raises:
        LogicError: When ``cache`` is neither a switch nor a directory, ``default_path`` is
            empty, or ``autoescape_service`` has no method ``autoescape_service_method``.
    """

    default_path: str = "%kernel.project_dir%/templates"
    paths: Mapping[str, str | None] = field(default_factory=dict[str, str | None])
    globals: Mapping[str, object] = field(default_factory=dict[str, object])
    autoescape_service: type | None = None
    autoescape_service_method: str = "__call__"
    cache: bool | str = True
    debug: bool | None = None
    strict_variables: bool | None = None
    auto_reload: bool | None = None
    optimized: bool = True
    file_name_pattern: tuple[str, ...] = ("*.j2", "*.jinja")
    trim_blocks: bool = True
    lstrip_blocks: bool = True
    keep_trailing_newline: bool = False
    cache_size: int = 400
    extensions: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        """Refuse a cache, a default path or an autoescape service that cannot be used."""
        # Read as given: an application's value need not be what the annotation says.
        cache = cast("object", self.cache)
        if not (isinstance(cache, bool) or (isinstance(cache, str) and cache)):
            raise LogicError(f"cache must be True, False or a directory, not {cache!r}.")
        if not self.default_path:
            raise LogicError("default_path must name the application's templates directory.")
        service = self.autoescape_service
        if service is not None and not _calls(service, self.autoescape_service_method):
            raise LogicError(
                f"autoescape_service_method must name a method of {service.__qualname__}; "
                f"it has no {self.autoescape_service_method}()."
            )


def _calls(service: type, method: str) -> bool:
    """Return whether instances of ``service`` have ``method``.

    Read from the class and its bases alone: a class itself is callable, so asking the class
    for ``__call__`` would find its metaclass's.
    """
    return any(callable(vars(klass).get(method)) for klass in service.__mro__)
