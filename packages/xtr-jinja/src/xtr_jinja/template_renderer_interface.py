"""What renders a template by name."""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol, runtime_checkable

if TYPE_CHECKING:
    from collections.abc import AsyncGenerator, Mapping

__all__ = ["TemplateRendererInterface"]


@runtime_checkable
class TemplateRendererInterface(Protocol):
    """Renders a template — whole, piece by piece, or one block of it — by its name.

    A name is what the loader resolves: ``"@<bundle name>/<path>"`` for a template a bundle
    ships, a plain path for one of the application's.
    """

    async def render(self, name: str, context: Mapping[str, object] | None = None) -> str:
        """Return the template ``name`` rendered with ``context``.

        Raises:
            jinja2.TemplateNotFound: If no template has that name.
        """
        ...

    def stream(self, name: str, context: Mapping[str, object] | None = None) -> AsyncGenerator[str]:
        """Return the template ``name`` rendered with ``context``, piece by piece as it renders.

        A reader stopping before the end closes the generator, with
        ``async with contextlib.aclosing(renderer.stream(...)) as pieces:``, so the rendering
        stops there and what it holds is released at once.

        Raises:
            jinja2.TemplateNotFound: If no template has that name.
        """
        ...

    async def render_block(
        self, name: str, block: str, context: Mapping[str, object] | None = None
    ) -> str:
        """Return the block ``block`` of the template ``name`` rendered with ``context``.

        A block the template inherits renders as its layout defines it, and ``super()``
        reaches the block it overrides. A block no template of the chain defines renders
        empty. What a template does outside its blocks — an ``{% import %}``, a ``{% set %}``
        — does not run, in it or in its layouts: ``context`` carries what a block needs.

        Raises:
            jinja2.TemplateNotFound: If no template has that name.
        """
        ...
