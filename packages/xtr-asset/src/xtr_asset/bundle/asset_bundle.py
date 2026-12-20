"""The xtr-asset bundle: every configured asset package, and the registry resolving through them.

An application listing :class:`AssetBundle` gets, for each package of its
:class:`AssetConfig`, a :class:`~xtr_asset.PackageInterface`, a
:class:`~xtr_asset.VersionStrategyInterface` and — for a package with a
manifest — a :class:`~xtr_asset.ManifestInterface`, each qualified by the
package's name; the manifests are reachable by that name through a
``ServiceLocator[ManifestInterface]`` too. A :class:`~xtr_asset.Packages`
resolves every path through them, and an :class:`AssetPackageDescriptions`
says how each was configured.

An :class:`~xtr_asset.EntryTagRenderer` renders the tags of a Vite build's
entry points, from the package's :class:`~xtr_asset.DevServer` — reachable by
package name through a ``ServiceLocator[DevServer]`` — while the kernel runs
in debug mode and the dev server answers. What one response already rendered
is a :class:`~xtr_asset.RenderedTags` of its unit of work.

URLs are placed where the request being served was sent when the HTTP kernel's
bundle is active, and where the configuration says otherwise. Nothing is read
at build or boot: a manifest is read at its first lookup.

With the HTTP kernel's bundle active, the files of every package with a
``root`` are handed out by an
:class:`~xtr_asset.event_listener.AssetRequestListener` on its request event,
before routing. While it profiles requests, the profiler's ``asset`` panel
shows the entry tags each one wrote and the asset paths it resolved.
"""

from __future__ import annotations

from typing import Final, final, override

from xtr_dependency_injection import (
    Bundle,
    ContainerBuilder,
    ServiceConfigurator,
    as_bundle,
    bundle_active,
    required_bundle,
)

from xtr_asset.entry.rendered_tags import RenderedTags
from xtr_asset.event_listener.asset_request_listener import PRIORITY
from xtr_asset.exception import InvalidConfigurationError

from ._factories import (
    asset_request_listener,
    dev_server_factory,
    empty_version_strategy_factory,
    entry_tag_renderer,
    manifest_factory,
    manifest_version_strategy_factory,
    null_context,
    packages,
    path_package_factory,
    request_context,
    static_version_strategy_factory,
    storage_package_factory,
    url_package_factory,
)
from ._profiler import register_profiler
from .asset_config import AssetConfig
from .asset_package_descriptions import AssetPackageDescriptions
from .package_config import PackageConfig

__all__ = ["AssetBundle"]

#: The module holding the console commands, loaded when the console bundle is active.
_COMMANDS: Final = "xtr_asset.command"


@final
@required_bundle("xtr_console.bundle:ConsoleBundle", ignore_on_invalid=True)
@as_bundle("asset", config=AssetConfig)
class AssetBundle(Bundle[AssetConfig]):
    """Turns an :class:`AssetConfig` into a package per name, and the registry over them.

    The console is named by its ``"module:Class"`` string, so it joins only
    where its package is installed.
    """

    __slots__ = ()

    @override
    def load_extension(
        self,
        config: AssetConfig,
        services: ServiceConfigurator,
        builder: ContainerBuilder,
    ) -> None:
        """Register each package, its strategy and its manifest, the registry and the context.

        Raises:
            InvalidConfigurationError: When a package is kept in a storage
                while the storage bundle is not active.
        """
        storage_active = bundle_active(builder, "storage")
        for name, package in config.packages.items():
            if package.storage is not None and not storage_active:
                raise InvalidConfigurationError(
                    "storage",
                    f'the "{name}" asset package is kept in the "{package.storage}" storage, '
                    "but the storage bundle is not active: list StorageBundle, from "
                    "xtr_storage.bundle",
                )
            _register_manifest(services, name, package)
            _register_version_strategy(services, name, package)
            _register_package(services, name, package)
            _register_dev_server(services, name, package)

        _ = services.set(packages).set_argument("default_package", config.default_package)
        _ = services.set(entry_tag_renderer).set_argument("debug", "%kernel.debug%")
        # What one response rendered: one per unit of work, never shared between requests.
        _ = services.set(RenderedTags, lifetime="scoped")
        _ = services.set(AssetPackageDescriptions).set_argument(
            "packages", tuple(config.packages.items())
        )
        served = bundle_active(builder, "http_kernel")
        context = request_context if served else null_context
        _ = services.set(context).set_arguments(
            {"base_path": config.cli_base_path, "secure": config.cli_secure}
        )
        if served and any(package.root is not None for package in config.packages.values()):
            _register_delivery(services)
        register_profiler(services, builder)
        if bundle_active(builder, "console"):
            services.load(_COMMANDS)


def _register_manifest(services: ServiceConfigurator, name: str, package: PackageConfig) -> None:
    """Register the manifest of the package ``name``, when it reads one.

    A debug build reads it again once the build rewrote it.
    """
    if package.manifest is None:
        return
    _ = services.set(manifest_factory(name, package.manifest_format), qualifier=name).set_arguments(
        {
            "path": package.manifest,
            "project_dir": "%kernel.project_dir%",
            "reload": "%kernel.debug%",
        }
    )


def _register_version_strategy(
    services: ServiceConfigurator, name: str, package: PackageConfig
) -> None:
    """Register how the package ``name`` versions its paths: by manifest, by version, or not."""
    if package.manifest is not None:
        _ = services.set(manifest_version_strategy_factory(name), qualifier=name)
    elif package.version is not None:
        _ = services.set(static_version_strategy_factory(name), qualifier=name).set_arguments(
            {"version": package.version, "version_format": package.version_format}
        )
    else:
        _ = services.set(empty_version_strategy_factory(name), qualifier=name)


def _register_package(services: ServiceConfigurator, name: str, package: PackageConfig) -> None:
    """Register the package ``name``: through a storage, from other hosts, or under a path."""
    if package.storage is not None:
        _ = services.set(storage_package_factory(name, package.storage), qualifier=name)
    elif package.base_urls:
        _ = services.set(url_package_factory(name), qualifier=name).set_argument(
            "base_urls", package.base_urls
        )
    else:
        _ = services.set(path_package_factory(name), qualifier=name).set_argument(
            "base_path", package.url_prefix
        )


def _register_delivery(services: ServiceConfigurator) -> None:
    """Register the listener handing out the files of every package with a root.

    It answers on the HTTP kernel's request event, before routing, so the
    application needs no route for them.
    """
    # The HTTP kernel's bundle is active, so it and the dispatcher its bundle requires are
    # installed; neither is needed anywhere else.
    from xtr_event_dispatcher.bundle import LISTENER_TAG  # noqa: PLC0415 — optional peer
    from xtr_http_kernel import RequestEvent  # noqa: PLC0415 — optional peer

    _ = (
        services.set(asset_request_listener)
        .set_argument("project_dir", "%kernel.project_dir%")
        .add_tag(LISTENER_TAG, event=RequestEvent, method="on_request", priority=PRIORITY)
    )


def _register_dev_server(services: ServiceConfigurator, name: str, package: PackageConfig) -> None:
    """Register the dev server of the package ``name``, when it has one.

    It serves the package under the same prefix the application serves the build under.
    """
    if package.dev_server is None:
        return
    _ = services.set(dev_server_factory(name), qualifier=name).set_arguments(
        {
            "origin": package.dev_server,
            "url_prefix": package.url_prefix,
            "probe_enabled": package.dev_server_probe_enabled,
        }
    )
