"""Compiling every template ahead of its first render."""

from __future__ import annotations

from typing import TYPE_CHECKING, final, override

import jinja2

# Read at runtime: the container builds the warmer from its signature.
from xtr_dependency_injection import CacheWarmerInterface, ServiceLocator

from xtr_jinja.template_iterator import TemplateIterator  # noqa: TC001 — read at runtime, as above

if TYPE_CHECKING:
    from pathlib import Path

__all__ = ["TemplateCacheWarmer"]


@final
class TemplateCacheWarmer(CacheWarmerInterface):
    """Compiles every template into the environment's compiled-template cache.

    Optional: a template is also compiled the first time it is rendered, so skipping this
    costs a slower first render, never a wrong one. ``cache:warmup`` runs it.

    The environment is built only when the warmer runs, so a kernel booting with a cold cache
    — which builds every warmer and runs only those that are not optional — never builds it
    for this one.
    """

    __slots__ = ("_environments", "_iterator")

    def __init__(
        self, environments: ServiceLocator[jinja2.Environment], iterator: TemplateIterator
    ) -> None:
        """Compile the templates ``iterator`` names, through the environment ``environments`` holds.

        Args:
            environments: The environment, under no qualifier; built the first time it is
                asked for.
            iterator: The name of every template to compile.
        """
        self._environments = environments
        self._iterator = iterator

    @override
    async def warm_up(self, cache_dir: Path, build_dir: Path | None = None) -> None:
        """Compile every template, each one only once, skipping one that does not compile or read.

        A template that does not compile may call a function only an environment with some
        other bundle active has, so it is left to the first render — or to ``lint:jinja`` —
        to report. Nothing is rendered.

        The compiled templates go where the environment keeps them: its cache directory, not
        ``cache_dir``. An environment keeping none is not warmed at all.
        """
        del cache_dir, build_dir
        environment = await self._environments.get(None)
        if environment.bytecode_cache is None:
            return
        for name in self._iterator:
            _compile(environment, name)

    @override
    def is_optional(self) -> bool:
        """Tell that every template is also compiled the first time it is rendered."""
        return True


def _compile(environment: jinja2.Environment, name: str) -> None:
    """Load ``name``, which compiles it into the cache; one that does not compile is left.

    So is a file that is not UTF-8: the engine raises a decoding error reading it, and a
    warmer stopping there would leave every template after it cold.
    """
    try:
        _ = environment.get_template(name)
    except jinja2.TemplateError, UnicodeDecodeError:
        return
