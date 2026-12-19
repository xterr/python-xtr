"""The tags loading an entry point of a Vite build, from the build or from its dev server."""

from __future__ import annotations

from typing import TYPE_CHECKING, ClassVar, Final

from markupsafe import Markup

from xtr_asset.exception import ManifestError

from ._entry_graph import EntryGraph, is_stylesheet
from .tag import Tag

if TYPE_CHECKING:
    from collections.abc import Iterable, Mapping

    from xtr_dependency_injection import ServiceLocator

    from xtr_asset.manifest.manifest_interface import ManifestInterface
    from xtr_asset.packages import Packages

    from .dev_server import DevServer
    from .rendered_tags import RenderedTags
    from .tag import TagKind

__all__ = ["EntryTagRenderer"]

_CLIENT: Final = "@vite/client"
"""The script of the dev server that keeps a page in step with the sources."""

type _Attributes = Mapping[str, str | bool | None]
type _Planned = tuple[TagKind, str, str | None]
"""A tag to render: what it does, its URL, and the integrity of its file when known."""


class EntryTagRenderer:
    """Renders the tags loading an entry point — ``src/main.ts`` — of a package's Vite build.

    From the build, a page links the stylesheets first, so it is styled
    before it runs, then runs the entry as a module and preloads every chunk
    it imports, so the browser fetches them at once rather than one import
    after the other. A file the manifest writes an integrity hash for is
    checked against it.

    While developing — the kernel in debug mode, the package with a dev
    server, and that server answering — the dev server serves the entry
    instead, from its sources, with its client keeping the page in step with
    them; no build is needed then. Only the entry tags move to the dev
    server: an asset's URL still comes from the manifest. A content security
    policy must then let scripts load from the dev server's origin, and
    connections to it too, its websocket included.

    A tag whose URL the response already has is skipped, so two entries
    sharing a chunk load it once. Nothing here outlives a call: what a
    response rendered is the :class:`RenderedTags` it is handed.

    Open to one subclass: the
    :class:`~xtr_asset.data_collector.TraceableEntryTagRenderer` standing in
    for it while requests are profiled.
    """

    __slots__: ClassVar[tuple[str, ...]] = ("_debug", "_dev_servers", "_manifests", "_packages")

    def __init__(
        self,
        packages: Packages,
        manifests: ServiceLocator[ManifestInterface],
        dev_servers: ServiceLocator[DevServer],
        debug: bool,
    ) -> None:
        """Render the entries of ``packages``, from their manifests or their dev servers.

        Args:
            packages: Where each package's files are served from.
            manifests: Each package's manifest, by package name.
            dev_servers: Each package's dev server, by package name; a
                package without one is served from its build.
            debug: Whether the application runs in debug mode, the only one
                a dev server is used in.
        """
        self._packages: Packages = packages
        self._manifests: ServiceLocator[ManifestInterface] = manifests
        self._dev_servers: ServiceLocator[DevServer] = dev_servers
        self._debug: bool = debug

    async def script_tags(
        self,
        entry: str,
        rendered: RenderedTags,
        package: str | None,
        attributes: _Attributes,
    ) -> Markup:
        """Return the tags running ``entry`` of ``package``: its module and its preloads.

        Args:
            entry: The entry point, as the manifest names it.
            rendered: The URLs the response has tags for already, which this
                adds to.
            package: The package the entry belongs to; ``None`` for the
                default one.
            attributes: More attributes for every tag, such as a ``nonce``;
                they win over an ``integrity`` or ``crossorigin`` the tag
                would carry.

        Raises:
            PackageNotFoundError: When no package is called ``package``.
            ManifestError: When the package reads no manifest, or it cannot
                be read.
            EntryNotFoundError: When ``entry`` is no entry point of it.
            InvalidArgumentError: When an attribute name is not one.
        """
        name = self._name(package)
        dev_server = await self._running_dev_server(name)
        planned: list[_Planned]
        if dev_server is None:
            graph = await self._graph(entry, name)
            planned = await self._built(graph.scripts(), graph, package)
        else:
            kind: TagKind = "stylesheet" if is_stylesheet(entry) else "script"
            planned = [
                ("script", dev_server.url(_CLIENT), None),
                (kind, dev_server.url(entry), None),
            ]
        return _emitted(planned, rendered, attributes)

    async def link_tags(
        self,
        entry: str,
        rendered: RenderedTags,
        package: str | None,
        attributes: _Attributes,
    ) -> Markup:
        """Return the tags linking the stylesheets of ``entry`` of ``package``.

        From a dev server, a script entry has none: the dev server injects
        its stylesheets once the script runs.

        Takes and raises what :meth:`script_tags` does.
        """
        name = self._name(package)
        dev_server = await self._running_dev_server(name)
        planned: list[_Planned]
        if dev_server is None:
            graph = await self._graph(entry, name)
            planned = await self._built(graph.stylesheets(), graph, package)
        elif is_stylesheet(entry):
            planned = [("stylesheet", dev_server.url(entry), None)]
        else:
            planned = []
        return _emitted(planned, rendered, attributes)

    async def running_dev_server(self, package: str | None = None) -> DevServer | None:
        """Return the dev server the entries of ``package`` load from now; ``None`` for its build.

        That is the package's dev server while the application runs in debug
        mode and the dev server answers. The answer is kept for two seconds,
        so asking right after rendering tells which one the tags came from.

        Raises:
            PackageNotFoundError: When no package is called ``package``.
        """
        return await self._running_dev_server(self._name(package))

    def _name(self, package: str | None) -> str | None:
        """Return the name of the package ``package`` picks; ``None`` for an unnamed default."""
        # Asked for first, so a package nobody configured is refused by its name.
        _ = self._packages.package(package)
        return package if package is not None else self._packages.default_package_name

    async def _running_dev_server(self, name: str | None) -> DevServer | None:
        if not self._debug or name is None or not self._dev_servers.has(name):
            return None
        dev_server = await self._dev_servers.get(name)
        return dev_server if await dev_server.running() else None

    async def _graph(self, entry: str, name: str | None) -> EntryGraph:
        if name is None:
            raise ManifestError(
                None,
                "the default asset package is registered under no name, so it reads no "
                "manifest: name the package the entry belongs to",
            )
        if not self._manifests.has(name):
            raise ManifestError(
                None, f'the "{name}" asset package reads none, and its entries are read from one'
            )
        manifest = await self._manifests.get(name)
        source = f'the entry points of the "{name}" asset package'
        return EntryGraph.read(entry, await manifest.entries(), source)

    async def _built(
        self, files: Iterable[tuple[TagKind, str]], graph: EntryGraph, package: str | None
    ) -> list[_Planned]:
        """Return a tag for each of ``files``, at its URL, never versioned: its name is."""
        return [
            (kind, await self._packages.base_url(file, package), graph.integrities.get(file))
            for kind, file in files
        ]


def _emitted(
    planned: Iterable[_Planned], rendered: RenderedTags, attributes: _Attributes
) -> Markup:
    """Render each planned tag whose URL ``rendered`` has not, and record it there."""
    tags: list[Markup] = []
    for kind, url, integrity in planned:
        if url in rendered:
            continue
        tag = Tag(kind, url, _with_integrity(integrity, attributes))
        rendered.add(url)
        tags.append(tag.render())
    return Markup("\n").join(tags)


def _with_integrity(integrity: str | None, attributes: _Attributes) -> _Attributes:
    """Return ``attributes`` behind ``integrity``, fetched in the mode it is checked in."""
    if integrity is None:
        return attributes
    return {"integrity": integrity, "crossorigin": "anonymous", **attributes}
