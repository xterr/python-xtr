"""What renders a template by name."""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol, runtime_checkable

if TYPE_CHECKING:
    from collections.abc import AsyncIterator, Mapping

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

    def stream(self, name: str, context: Mapping[str, object] | None = None) -> AsyncIterator[str]:
        """Return the template ``name`` rendered with ``context``, piece by piece as it renders.

        Raises:
            jinja2.TemplateNotFound: If no template has that name.
        """
        ...

    async def render_block(
        self, name: str, block: str, context: Mapping[str, object] | None = None
    ) -> str:
        """Return the block ``block`` of the template ``name`` rendered with ``context``.

        A block the template does not define renders empty.

        Raises:
            jinja2.TemplateNotFound: If no template has that name.
        """
        ...
