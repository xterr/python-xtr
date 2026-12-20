"""Every asset package of an application, by name."""

from __future__ import annotations

from typing import TYPE_CHECKING, ClassVar

from .exception import PackageNotFoundError

if TYPE_CHECKING:
    from collections.abc import Mapping

    from .package_interface import PackageInterface

__all__ = ["Packages"]


class Packages:
    """Every asset package of an application: a default one, and others by name.

    What templates and code resolve asset URLs through: a path names no
    package and goes to the default one — the build's own output, usually —
    or names the package it belongs to, ``cdn`` or ``uploads``.

    A path that already is a URL of its own passes through whichever package
    resolves it, so a path must never come from a request or a user.

    Open to one subclass: the
    :class:`~xtr_asset.data_collector.TraceablePackages` standing in for it
    while requests are profiled.
    """

    __slots__: ClassVar[tuple[str, ...]] = (
        "_default_package",
        "_default_package_name",
        "_packages",
    )

    def __init__(
        self,
        default_package: PackageInterface,
        packages: Mapping[str, PackageInterface],
    ) -> None:
        """Resolve paths through ``default_package`` unless they name one of ``packages``.

        Args:
            default_package: The package a path naming none belongs to; one
                of ``packages`` itself, usually.
            packages: Every other package, by the name a path gives.
        """
        self._default_package: PackageInterface = default_package
        self._packages: Mapping[str, PackageInterface] = packages
        self._default_package_name: str | None = next(
            (name for name, package in packages.items() if package is default_package), None
        )

    @property
    def default_package_name(self) -> str | None:
        """The name the default package is registered under; ``None`` when it is none of them.

        What else a package has — its manifest, its dev server — is found by
        its name, so this is how a path naming no package finds them.
        """
        return self._default_package_name

    def package(self, name: str | None = None) -> PackageInterface:
        """Return the package called ``name``, or the default one for ``None``.

        Raises:
            PackageNotFoundError: When no package is called ``name``.
        """
        if name is None:
            return self._default_package
        package = self._packages.get(name)
        if package is None:
            raise PackageNotFoundError(name, tuple(sorted(self._packages)))
        return package

    async def url(self, path: str, package: str | None = None) -> str:
        """Return the URL of ``path`` in the package called ``package``, versioned.

        Raises:
            PackageNotFoundError: When no package is called ``package``.
            AssetError: When that package cannot version ``path``.
        """
        return await self.package(package).url(path)

    async def version(self, path: str, package: str | None = None) -> str:
        """Return the version of ``path`` in the package called ``package``.

        Raises:
            PackageNotFoundError: When no package is called ``package``.
            AssetError: When that package cannot version ``path``.
        """
        return await self.package(package).version(path)

    async def base_url(self, path: str, package: str | None = None) -> str:
        """Return the URL of ``path`` in the package called ``package``, never versioned.

        Raises:
            PackageNotFoundError: When no package is called ``package``.
        """
        return await self.package(package).base_url(path)
