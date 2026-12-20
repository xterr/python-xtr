"""The ``asset*`` and ``entry_*_tags`` functions, over the application's asset packages."""

from __future__ import annotations

from typing import TYPE_CHECKING, Literal, final, override

# Read at runtime: the container builds the extension from its constructor's annotations.
from xtr_asset import EntryTagRenderer, ManifestError, ManifestInterface, Packages, RenderedTags
from xtr_dependency_injection import ServiceLocator, current_unit_of_work

from xtr_jinja.exception import JinjaRuntimeError

from .abstract_extension import AbstractExtension

if TYPE_CHECKING:
    from collections.abc import Callable, Mapping

    from markupsafe import Markup
    from xtr_service_contracts import ContainerInterface

__all__ = ["AssetExtension"]

type _Attributes = Mapping[str, str | bool | None]


@final
class AssetExtension(AbstractExtension):
    """Writes the URLs of built files, and the tags loading a build's entry points, in templates.

    ``asset('images/logo.png')`` is the URL of a file, versioned by its package;
    ``entry_link_tags('src/main.ts')`` and ``entry_script_tags('src/main.ts')`` are the
    stylesheets, the module and the preloads an entry point needs. Each takes the name of the
    package the path belongs to, the default one when none is named.

    Every function is ``async``: the engine folds a synchronous call with constant arguments
    into the compiled template, and a URL read from a manifest a build rewrites must be read
    on every render. The tags of an entry skip the files the response loads already, which the
    unit of work the template renders in keeps; while the content security policy bundle is
    active, each tag carries that unit's nonce too, unless the template gives one.
    """

    __slots__ = ("_adds_nonce", "_manifests", "_packages", "_renderer")

    def __init__(
        self,
        packages: Packages,
        renderer: EntryTagRenderer,
        manifests: ServiceLocator[ManifestInterface],
        adds_nonce: bool,
    ) -> None:
        """Resolve paths through ``packages`` and entry tags through ``renderer``.

        Args:
            packages: Every asset package, by name.
            renderer: What renders an entry point's tags.
            manifests: Each package's manifest, by package name, which integrity is read from.
            adds_nonce: Whether a tag carries the request's nonce: the content security policy
                bundle is active.
        """
        self._packages = packages
        self._renderer = renderer
        self._manifests = manifests
        self._adds_nonce = adds_nonce

    @override
    def get_functions(self) -> Mapping[str, Callable[..., object]]:
        return {
            "asset": self.asset,
            "asset_version": self.asset_version,
            "asset_integrity": self.asset_integrity,
            "entry_script_tags": self.entry_script_tags,
            "entry_link_tags": self.entry_link_tags,
        }

    async def asset(self, path: str, package: str | None = None) -> str:
        """Return the URL of ``path`` in ``package``, versioned.

        Raises:
            PackageNotFoundError: When no package is called ``package``.
            AssetNotFoundError: When the package's manifest has no such path.
        """
        return await self._packages.url(path, package)

    async def asset_version(self, path: str, package: str | None = None) -> str:
        """Return the version of ``path`` in ``package``: the built file, for a manifest.

        Raises:
            PackageNotFoundError: When no package is called ``package``.
            AssetNotFoundError: When the package's manifest has no such path.
        """
        return await self._packages.version(path, package)

    async def asset_integrity(self, path: str, package: str | None = None) -> str:
        """Return the integrity hash the manifest of ``package`` wrote for ``path``, or ``""``.

        Raises:
            PackageNotFoundError: When no package is called ``package``.
            ManifestError: When the package reads no manifest, or it cannot be read.
            AssetNotFoundError: When the manifest has no such path.
        """
        # Asked for first, so a package nobody configured is refused by its name.
        _ = self._packages.package(package)
        name = package if package is not None else self._packages.default_package_name
        if name is None:
            raise ManifestError(
                None,
                "the default asset package is registered under no name, so it reads no "
                "manifest: name the package the path belongs to",
            )
        if not self._manifests.has(name):
            raise ManifestError(
                None, f'the "{name}" asset package reads none, and integrity is read from one'
            )
        entry = await (await self._manifests.get(name)).entry(path)
        return entry.integrity or ""

    async def entry_script_tags(
        self, entry: str, package: str | None = None, attributes: _Attributes | None = None
    ) -> Markup:
        """Return the tags running ``entry`` of ``package``: its module and its preloads.

        Args:
            entry: The entry point, as the manifest names it.
            package: The package it belongs to; the default one for ``None``.
            attributes: More attributes for every tag. A ``nonce`` given here wins over the
                request's.

        Raises:
            JinjaRuntimeError: If no unit of work is open where the template is rendered.
            PackageNotFoundError: When no package is called ``package``.
            ManifestError: When the package reads no manifest, or it cannot be read.
            EntryNotFoundError: When ``entry`` is no entry point of it.
        """
        unit = _unit_of_work("entry_script_tags")
        rendered = await unit.get(RenderedTags)
        written = await self._with_nonce(unit, "script", attributes)
        return await self._renderer.script_tags(entry, rendered, package, written)

    async def entry_link_tags(
        self, entry: str, package: str | None = None, attributes: _Attributes | None = None
    ) -> Markup:
        """Return the tags linking the stylesheets of ``entry`` of ``package``.

        Takes and raises what :meth:`entry_script_tags` does.
        """
        unit = _unit_of_work("entry_link_tags")
        rendered = await unit.get(RenderedTags)
        written = await self._with_nonce(unit, "style", attributes)
        return await self._renderer.link_tags(entry, rendered, package, written)

    async def _with_nonce(
        self,
        unit: ContainerInterface,
        usage: Literal["script", "style"],
        attributes: _Attributes | None,
    ) -> _Attributes:
        """Return ``attributes`` with the request's nonce, signing ``usage``, unless one is given.

        A tag of the script side — a dev server's stylesheet entry included — is written with
        the script nonce: the request has one nonce, the same value for scripts and styles.
        """
        given = dict(attributes or {})
        if not self._adds_nonce or "nonce" in given:
            return given
        # Imported here: xtr-csp is optional; adds_nonce says its bundle is active.
        from xtr_csp import PolicyContext  # noqa: PLC0415 — optional peer

        policy_context = await unit.get(PolicyContext)
        return {**given, "nonce": policy_context.nonce(usage)}


def _unit_of_work(function: str) -> ContainerInterface:
    """Return the unit of work the template renders in.

    Raises:
        JinjaRuntimeError: If none is open.
    """
    unit = current_unit_of_work()
    if unit is None:
        raise JinjaRuntimeError(
            f'The "{function}" function skips the files the current unit of work loaded '
            "already, and none is open: render the template while handling a request."
        )
    return unit
