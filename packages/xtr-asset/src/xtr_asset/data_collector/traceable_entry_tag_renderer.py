"""An entry tag renderer that notes, for the profiled request, every entry it wrote tags for."""

from __future__ import annotations

from typing import TYPE_CHECKING, ClassVar, final, override

from xtr_asset.entry.entry_tag_renderer import EntryTagRenderer

from .rendered_entry import RenderedEntry

if TYPE_CHECKING:
    from collections.abc import Mapping

    from markupsafe import Markup
    from xtr_http_kernel.data_collector import RequestTrace

    from xtr_asset.entry.dev_server import DevServer
    from xtr_asset.entry.rendered_tags import RenderedTags

__all__ = ["TraceableEntryTagRenderer"]


@final
class TraceableEntryTagRenderer(EntryTagRenderer):
    """Renders through another renderer, noting each entry's tags into the request's trace.

    It stands in for the renderer wherever one is asked for — the template functions — so it
    is one, and writes exactly the tags the renderer it wraps writes. What is noted is the
    entry, the package named, each tag written and the origin of the dev server they load
    from, if any; an entry that raises is not noted, and what it raised goes on unchanged.

    Which dev server the tags load from is asked once they are written: the dev server keeps
    its answer for two seconds, so it is the answer the tags were written by, and asking
    opens no second connection. Outside a profiled request nothing is noted and nothing is
    asked.
    """

    __slots__: ClassVar[tuple[str, ...]] = ("_decorated", "_trace")

    def __init__(  # pyright: ignore[reportMissingSuperCall] -- every entry goes to ``renderer``, which holds the packages and the manifests; this renderer holds none of its own.
        self, renderer: EntryTagRenderer, trace: RequestTrace[RenderedEntry]
    ) -> None:
        """Render through ``renderer``, noting each entry of a profiled request into ``trace``."""
        self._decorated = renderer
        self._trace = trace

    @override
    async def script_tags(
        self,
        entry: str,
        rendered: RenderedTags,
        package: str | None,
        attributes: Mapping[str, str | bool | None],
    ) -> Markup:
        tags = await self._decorated.script_tags(entry, rendered, package, attributes)
        if self._trace.is_recording():
            origin = await self._dev_server_origin(package)
            self._trace.record(RenderedEntry("script", entry, package, _each_tag(tags), origin))
        return tags

    @override
    async def link_tags(
        self,
        entry: str,
        rendered: RenderedTags,
        package: str | None,
        attributes: Mapping[str, str | bool | None],
    ) -> Markup:
        tags = await self._decorated.link_tags(entry, rendered, package, attributes)
        if self._trace.is_recording():
            origin = await self._dev_server_origin(package)
            self._trace.record(RenderedEntry("link", entry, package, _each_tag(tags), origin))
        return tags

    @override
    async def running_dev_server(self, package: str | None = None) -> DevServer | None:
        return await self._decorated.running_dev_server(package)

    async def _dev_server_origin(self, package: str | None) -> str | None:
        dev_server = await self._decorated.running_dev_server(package)
        return dev_server.origin if dev_server is not None else None


def _each_tag(tags: Markup) -> tuple[str, ...]:
    """Return each tag of ``tags``, which the renderer writes one per line."""
    return tuple(str(tags).splitlines())
