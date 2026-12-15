"""Rendering templates by name through an async environment."""

from __future__ import annotations

from typing import TYPE_CHECKING, cast, final
from weakref import WeakKeyDictionary

import jinja2
from jinja2 import nodes

from .exception import LogicError

if TYPE_CHECKING:
    from collections.abc import AsyncGenerator, AsyncIterator, Callable, Iterator, Mapping

    from jinja2.runtime import Context

__all__ = ["TemplateRenderer"]


@final
class TemplateRenderer:
    """Renders templates by name through an async environment.

    Rendering never blocks on what a template awaits — an ``async`` filter, an awaitable
    variable — so a template can reach a service that answers asynchronously.

    Raises:
        LogicError: If the environment's templates do not compile to coroutines.
    """

    __slots__ = ("_environment", "_extended")

    def __init__(self, environment: jinja2.Environment) -> None:
        """Render through ``environment``, built with ``enable_async=True``."""
        if not environment.is_async:
            raise LogicError(
                "A template renderer renders through an async environment: build it with "
                "enable_async=True."
            )
        self._environment = environment
        # What each loaded template extends, read from its source once: a template reloaded
        # after an edit is another object, read again.
        self._extended: WeakKeyDictionary[jinja2.Template, str | None] = WeakKeyDictionary()

    async def render(self, name: str, context: Mapping[str, object] | None = None) -> str:
        """Return the template ``name`` rendered with ``context``.

        Raises:
            jinja2.TemplateNotFound: If no template has that name.
        """
        template = self._environment.get_template(name)
        return await template.render_async({} if context is None else dict(context))

    def stream(self, name: str, context: Mapping[str, object] | None = None) -> AsyncGenerator[str]:
        """Return the template ``name`` rendered with ``context``, piece by piece as it renders.

        The template is loaded now; it renders as the pieces are read. A reader stopping
        before the end closes the generator, ``async with contextlib.aclosing(...)``, so what
        the template has open is released then rather than whenever the generator is
        collected.

        Raises:
            jinja2.TemplateNotFound: If no template has that name.
        """
        template = self._environment.get_template(name)
        return template.generate_async({} if context is None else dict(context))

    async def render_block(
        self, name: str, block: str, context: Mapping[str, object] | None = None
    ) -> str:
        """Return the block ``block`` of the template ``name`` rendered with ``context``.

        A block the template inherits renders as its layout defines it, and ``super()``
        reaches the block it overrides. What a template does outside its blocks — an
        ``{% import %}``, a ``{% set %}`` — does not run, in it or in its layouts: ``context``
        carries what a block needs. The
        layout is the one a constant ``{% extends %}`` at the top of the template names, up
        the whole chain; a template choosing its layout as it renders — from a variable, or
        under a condition — has its own blocks only. A block no template of the chain defines
        renders empty. An error the block raises points at the template line it was raised
        from, as it does when the whole template renders.

        Raises:
            jinja2.TemplateNotFound: If no template has that name, or one it extends.
            jinja2.TemplateRuntimeError: If the template extends itself, directly or through
                its layouts.
        """
        template = self._environment.get_template(name)
        rendering = template.new_context({} if context is None else dict(context))
        # The blocks of every layout go after the template's own, nearest first, as the
        # engine's own code for an extends adds them: super() finds the next one in the list.
        for layout in self._layouts_of(template):
            for block_name, render in layout.blocks.items():
                rendering.blocks.setdefault(block_name, []).append(render)
        renders = rendering.blocks.get(block)
        if renders is None:
            return ""
        # The engine types a block by its synchronous rendering; an async environment's
        # blocks render to async iterators.
        chunks = cast("Callable[[Context], AsyncIterator[str]]", renders[0])(rendering)
        try:
            return "".join([chunk async for chunk in chunks])
        except Exception:  # noqa: BLE001 — the engine raises it again, pointing at the template line
            self._environment.handle_exception()

    def _layouts_of(self, template: jinja2.Template) -> Iterator[jinja2.Template]:
        """Yield the template ``template`` extends, then the one that one extends, and up."""
        seen = [template.name]
        extended = self._extended_by(template)
        while extended is not None:
            template = self._environment.get_template(extended, template.name)
            if template.name in seen:
                raise jinja2.TemplateRuntimeError(
                    f"{seen[0]!r} extends itself through {template.name!r}."
                )
            seen.append(template.name)
            yield template
            extended = self._extended_by(template)

    def _extended_by(self, template: jinja2.Template) -> str | None:
        """Return the name a constant ``{% extends %}`` at the top of ``template`` gives."""
        if template not in self._extended:
            self._extended[template] = _extended_name(self._environment, template)
        return self._extended[template]


def _extended_name(environment: jinja2.Environment, template: jinja2.Template) -> str | None:
    """Read the name ``template`` extends from its source; ``None`` when no constant names one.

    The compiled template does not keep the name, so its source is parsed again. Only a
    template loaded by name through the loader — every one :meth:`TemplateRenderer.render_block`
    reaches — has a source to read.
    """
    if environment.loader is None or template.name is None:
        return None
    source, filename, _ = environment.loader.get_source(environment, template.name)
    tree = environment.parse(source, template.name, filename)
    match next((node for node in tree.body if isinstance(node, nodes.Extends)), None):
        case nodes.Extends(template=nodes.Const(value=str() as extended)):
            return extended
        case _:
            return None
