"""Rendering templates by name through an async environment."""

from __future__ import annotations

from typing import TYPE_CHECKING, cast, final

from .exception import LogicError

if TYPE_CHECKING:
    from collections.abc import AsyncIterator, Callable, Mapping

    import jinja2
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

    __slots__ = ("_environment",)

    def __init__(self, environment: jinja2.Environment) -> None:
        """Render through ``environment``, built with ``enable_async=True``."""
        if not environment.is_async:
            raise LogicError(
                "A template renderer renders through an async environment: build it with "
                "enable_async=True."
            )
        self._environment = environment

    async def render(self, name: str, context: Mapping[str, object] | None = None) -> str:
        """Return the template ``name`` rendered with ``context``.

        Raises:
            jinja2.TemplateNotFound: If no template has that name.
        """
        template = self._environment.get_template(name)
        return await template.render_async({} if context is None else dict(context))

    def stream(self, name: str, context: Mapping[str, object] | None = None) -> AsyncIterator[str]:
        """Return the template ``name`` rendered with ``context``, piece by piece as it renders.

        The template is loaded now; it renders as the pieces are read, and stops when the
        reader stops reading.

        Raises:
            jinja2.TemplateNotFound: If no template has that name.
        """
        template = self._environment.get_template(name)
        return template.generate_async({} if context is None else dict(context))

    async def render_block(
        self, name: str, block: str, context: Mapping[str, object] | None = None
    ) -> str:
        """Return the block ``block`` of the template ``name`` rendered with ``context``.

        A block the template does not define renders empty. An error the block raises points
        at the template line it was raised from, as it does when the whole template renders.

        Raises:
            jinja2.TemplateNotFound: If no template has that name.
        """
        template = self._environment.get_template(name)
        render = template.blocks.get(block)
        if render is None:
            return ""
        # The engine types a block by its synchronous rendering; an async environment's
        # blocks render to async iterators.
        chunks = cast("Callable[[Context], AsyncIterator[str]]", render)(
            template.new_context({} if context is None else dict(context))
        )
        try:
            return "".join([chunk async for chunk in chunks])
        except Exception:  # noqa: BLE001 — the engine raises it again, pointing at the template line
            self._environment.handle_exception()
