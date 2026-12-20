"""An asset registry that notes, for the profiled request, every path resolved through it."""

from __future__ import annotations

from typing import TYPE_CHECKING, ClassVar, final, override

from xtr_asset.packages import Packages

from .asset_lookup import AssetLookup

if TYPE_CHECKING:
    from xtr_http_kernel.data_collector import RequestTrace

    from xtr_asset.package_interface import PackageInterface

__all__ = ["TraceablePackages"]


@final
class TraceablePackages(Packages):
    """Resolves through another registry, noting each URL and version into the request's trace.

    It stands in for the registry wherever one is asked for — the entry tag renderer, the
    template functions, the commands — so it is one, and answers every question as the
    registry it wraps does. What is noted is the path, the name of the package it resolved
    through and the answer; a lookup that raises is not noted, and what it raised goes on
    unchanged. Outside a profiled request nothing is noted.

    A path resolved through a package handed out by :meth:`package` is not noted: only the
    registry's own lookups are.
    """

    __slots__: ClassVar[tuple[str, ...]] = ("_decorated", "_trace")

    def __init__(  # pyright: ignore[reportMissingSuperCall] -- every question goes to ``packages``, which holds the packages; this registry holds none of its own.
        self, packages: Packages, trace: RequestTrace[AssetLookup]
    ) -> None:
        """Resolve through ``packages``, noting each lookup of a profiled request into ``trace``."""
        self._decorated = packages
        self._trace = trace

    @property
    @override
    def default_package_name(self) -> str | None:
        return self._decorated.default_package_name

    @override
    def package(self, name: str | None = None) -> PackageInterface:
        return self._decorated.package(name)

    @override
    async def url(self, path: str, package: str | None = None) -> str:
        url = await self._decorated.url(path, package)
        self._trace.record(AssetLookup("url", path, self._name(package), url))
        return url

    @override
    async def version(self, path: str, package: str | None = None) -> str:
        version = await self._decorated.version(path, package)
        self._trace.record(AssetLookup("version", path, self._name(package), version))
        return version

    @override
    async def base_url(self, path: str, package: str | None = None) -> str:
        url = await self._decorated.base_url(path, package)
        self._trace.record(AssetLookup("base_url", path, self._name(package), url))
        return url

    def _name(self, package: str | None) -> str | None:
        """Return the name of the package a lookup went to: the one asked, else the default's."""
        return package if package is not None else self._decorated.default_package_name
