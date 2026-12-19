"""What the bundle registers: each package, and the registry and entry tag renderer over them.

For each package, that is its manifest, its version strategy, the package itself and its dev
server.

The container reads each factory's annotations at runtime to key the service and to know what
to hand it, so everything they name is imported here, not only while type checking. Where what
a factory is handed depends on the package's name — its own manifest, its own strategy, the
storage it names — its annotations are written onto it here rather than in its signature.

Every factory is handed the settings it reads as arguments of its own, rather than closing over
them, so a value given as ``env(...)`` is read when the service is built. Nothing reads a file:
a manifest is read at its first lookup.
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import Annotated, Literal, assert_never

from xtr_clock import SystemClock
from xtr_dependency_injection import ServiceLocator, Target, named_factory

from xtr_asset.context.context_interface import ContextInterface
from xtr_asset.context.null_context import NullContext
from xtr_asset.context.request_context import RequestContext
from xtr_asset.entry.dev_server import DevServer
from xtr_asset.entry.entry_tag_renderer import EntryTagRenderer
from xtr_asset.event_listener.asset_request_listener import AssetRequestListener
from xtr_asset.manifest.flat_manifest import FlatManifest
from xtr_asset.manifest.manifest_interface import ManifestInterface
from xtr_asset.manifest.vite_manifest import ViteManifest
from xtr_asset.package_interface import PackageInterface
from xtr_asset.packages import Packages
from xtr_asset.path_package import PathPackage
from xtr_asset.storage_package import StoragePackage
from xtr_asset.url_package import UrlPackage
from xtr_asset.version_strategy.empty_version_strategy import EmptyVersionStrategy
from xtr_asset.version_strategy.manifest_version_strategy import ManifestVersionStrategy
from xtr_asset.version_strategy.static_version_strategy import StaticVersionStrategy
from xtr_asset.version_strategy.version_strategy_interface import VersionStrategyInterface

from .asset_package_descriptions import AssetPackageDescriptions

__all__ = [
    "asset_request_listener",
    "dev_server_factory",
    "empty_version_strategy_factory",
    "entry_tag_renderer",
    "manifest_factory",
    "manifest_version_strategy_factory",
    "null_context",
    "packages",
    "path_package_factory",
    "request_context",
    "static_version_strategy_factory",
    "storage_package_factory",
    "url_package_factory",
]


def manifest_factory(
    name: str, manifest_format: Literal["vite", "flat"]
) -> Callable[..., ManifestInterface]:
    """Return the factory of the manifest of the package ``name``, read in ``manifest_format``.

    It is handed the manifest's path, the project directory a relative path is read from, and
    whether the file is read again once a build rewrote it.
    """
    match manifest_format:
        case "vite":
            manifest_class: type[ViteManifest | FlatManifest] = ViteManifest
        case "flat":
            manifest_class = FlatManifest
        case _:  # pragma: no cover -- exhaustive over the formats a package accepts
            assert_never(manifest_format)

    def manifest(path: str, project_dir: str, reload: bool) -> ManifestInterface:
        return manifest_class(Path(project_dir) / path, reload=reload)

    return named_factory(manifest, f"asset_manifest_{name}")


def manifest_version_strategy_factory(name: str) -> Callable[..., VersionStrategyInterface]:
    """Return the factory versioning the paths of the package ``name`` through its manifest."""

    def version_strategy(manifest: ManifestInterface) -> VersionStrategyInterface:
        return ManifestVersionStrategy(manifest)

    version_strategy.__annotations__ = {
        "manifest": Annotated[ManifestInterface, Target(name)],
        "return": VersionStrategyInterface,
    }
    return named_factory(version_strategy, f"asset_version_strategy_{name}")


def static_version_strategy_factory(name: str) -> Callable[..., VersionStrategyInterface]:
    """Return the factory versioning the paths of the package ``name`` with one version."""

    def version_strategy(version: str, version_format: str | None) -> VersionStrategyInterface:
        if version_format is None:
            return StaticVersionStrategy(version)
        return StaticVersionStrategy(version, version_format)

    return named_factory(version_strategy, f"asset_version_strategy_{name}")


def empty_version_strategy_factory(name: str) -> Callable[..., VersionStrategyInterface]:
    """Return the factory leaving the paths of the package ``name`` unversioned."""

    def version_strategy() -> VersionStrategyInterface:
        return EmptyVersionStrategy()

    return named_factory(version_strategy, f"asset_version_strategy_{name}")


def path_package_factory(name: str) -> Callable[..., PackageInterface]:
    """Return the factory of the package ``name``, served by the application under a path."""

    def package(
        base_path: str, version_strategy: VersionStrategyInterface, context: ContextInterface
    ) -> PackageInterface:
        return PathPackage(base_path, version_strategy, context)

    package.__annotations__ = {
        "base_path": str,
        "version_strategy": Annotated[VersionStrategyInterface, Target(name)],
        "context": ContextInterface,
        "return": PackageInterface,
    }
    return named_factory(package, f"asset_package_{name}")


def url_package_factory(name: str) -> Callable[..., PackageInterface]:
    """Return the factory of the package ``name``, served from other hosts."""

    def package(
        base_urls: tuple[str, ...],
        version_strategy: VersionStrategyInterface,
        context: ContextInterface,
    ) -> PackageInterface:
        return UrlPackage(base_urls, version_strategy, context)

    package.__annotations__ = {
        "base_urls": tuple[str, ...],
        "version_strategy": Annotated[VersionStrategyInterface, Target(name)],
        "context": ContextInterface,
        "return": PackageInterface,
    }
    return named_factory(package, f"asset_package_{name}")


def storage_package_factory(name: str, storage: str) -> Callable[..., PackageInterface]:
    """Return the factory of the package ``name``, addressed through the storage ``storage``.

    Reached only once the storage bundle is active, so its package is installed.
    """
    # The storage extra: importable here, and only here, once its bundle is active.
    from xtr_storage import StorageOperatorInterface  # noqa: PLC0415

    def package(
        storage_operator: StorageOperatorInterface, version_strategy: VersionStrategyInterface
    ) -> PackageInterface:
        return StoragePackage(storage_operator, version_strategy)

    package.__annotations__ = {
        "storage_operator": Annotated[StorageOperatorInterface, Target(storage)],
        "version_strategy": Annotated[VersionStrategyInterface, Target(name)],
        "return": PackageInterface,
    }
    return named_factory(package, f"asset_package_{name}")


async def packages(
    package_locator: ServiceLocator[PackageInterface],
    default_package: str | None,
    context: ContextInterface,
) -> Packages:
    """Build the registry of every package, and the default one a path naming none goes to.

    The default is the package ``default_package`` names; else the only package there is; else
    one leaving paths unversioned at the application's root.
    """
    named = {str(name): package async for name, package in package_locator}
    if default_package is not None:
        default = named[default_package]
    elif len(named) == 1:
        (default,) = named.values()
    else:
        default = PathPackage("", EmptyVersionStrategy(), context)
    return Packages(default, named)


def dev_server_factory(name: str) -> Callable[..., DevServer]:
    """Return the factory of the dev server serving the entries of the package ``name``.

    How long whether it runs is remembered is read off the system's clock.
    """

    def dev_server(origin: str, url_prefix: str, probe_enabled: bool) -> DevServer:
        return DevServer(origin, url_prefix, probe_enabled, SystemClock())

    return named_factory(dev_server, f"asset_dev_server_{name}")


def entry_tag_renderer(
    packages: Packages,
    manifests: ServiceLocator[ManifestInterface],
    dev_servers: ServiceLocator[DevServer],
    debug: bool,
) -> EntryTagRenderer:
    """Render the entry tags of every package, from its dev server only in debug mode."""
    return EntryTagRenderer(packages, manifests, dev_servers, debug)


def asset_request_listener(
    descriptions: AssetPackageDescriptions,
    manifest_locator: ServiceLocator[ManifestInterface],
    project_dir: str,
) -> AssetRequestListener:
    """Hand out the files of every package with a root, read from the project directory."""
    return AssetRequestListener(descriptions, manifest_locator, project_dir)


def request_context(base_path: str, secure: bool) -> ContextInterface:
    """Read where the application is served from off each request; outside one, from these."""
    return RequestContext(NullContext(base_path, secure))


def null_context(base_path: str, secure: bool) -> ContextInterface:
    """Say the application is served under ``base_path``, ``secure`` or not, at every call."""
    return NullContext(base_path, secure)
