"""Hands a request for a delivered file to its package's responder, before anything else runs."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Final, cast, final, override

from starlette.responses import Response

from xtr_asset.allow_list import AllowList
from xtr_asset.cache_policy import CachePolicy
from xtr_asset.responder.asset_responder import AssetResponder

if TYPE_CHECKING:
    from collections.abc import Mapping

    from starlette.types import Receive, Scope, Send
    from xtr_dependency_injection import ServiceLocator
    from xtr_http_kernel import RequestEvent

    from xtr_asset.bundle.asset_package_descriptions import AssetPackageDescriptions
    from xtr_asset.bundle.package_config import PackageConfig
    from xtr_asset.manifest.manifest_interface import ManifestInterface

__all__ = ["PRIORITY", "AssetRequestListener"]

PRIORITY: Final = 4097
"""Where the listener sits on the request event: before every listener working on the request.

Above the request id (4096), the locale (16 and 15), the security firewall
(8) and every listener at the default priority, so none of them does work —
opening a session, authenticating — for a file anyone may fetch. Below the
profiler's request half (16384), whose response half runs on every response
an asset's included: it must have opened the request's profile first, or the
response names a profile that is never stored.
"""

_DELIVERED_METHODS: Final = frozenset({"GET", "HEAD"})


@final
@dataclass(frozen=True, slots=True)
class _Delivery:
    """A package the application hands the files of out, and where."""

    name: str
    mount_path: str
    directory: Path
    package: PackageConfig


@final
class AssetRequestListener:
    """Answers a request for a file of a package with a ``root``, from that directory.

    A ``GET`` or ``HEAD`` whose path, after the path the application is served
    at, starts with a package's ``url_prefix`` and ``/`` is answered by that
    package's :class:`~xtr_asset.AssetResponder`, the prefix taken off: the
    application never sees it, and the request listeners after this one do
    not run — no session is opened, no firewall asked, no request id settled.
    The response listeners still run, so whatever they add to every response
    — a content security policy, ``nosniff``, the profiler's token — goes on
    the file too. Any other request is left to the application. Where
    prefixes nest, the longest one answers.

    Each package's responder is built at its first request and kept: it
    depends on the configuration alone, so one serves every request. A
    relative ``root`` is read from the project directory.
    """

    __slots__ = ("_deliveries", "_manifest_locator", "_responders")

    def __init__(
        self,
        descriptions: AssetPackageDescriptions,
        manifest_locator: ServiceLocator[ManifestInterface],
        project_dir: str,
    ) -> None:
        """Hand out the files of each package of ``descriptions`` that has a ``root``.

        Args:
            descriptions: The configured packages.
            manifest_locator: Each package's manifest, by package name: what
                a package with one hands out.
            project_dir: The directory a relative ``root`` is read from.
        """
        deliveries = [
            _Delivery(name, f"/{package.url_prefix.strip('/')}", Path(project_dir) / root, package)
            for name, package in descriptions.packages
            if (root := package.root) is not None
        ]
        self._deliveries = sorted(
            deliveries, key=lambda delivery: len(delivery.mount_path), reverse=True
        )
        self._manifest_locator = manifest_locator
        self._responders: dict[str, AssetResponder] = {}

    async def on_request(self, event: RequestEvent) -> None:
        """Answer with the file asked for, when it is under a delivered package."""
        request = event.request
        if request.get_method() not in _DELIVERED_METHODS:
            return
        route_path = _route_path(request.get_server_params())
        if route_path is None:
            return
        for delivery in self._deliveries:
            if route_path.startswith(f"{delivery.mount_path}/"):
                responder = await self._responder(delivery)
                event.set_response(_MountedResponse(responder, delivery.mount_path))
                return

    async def _responder(self, delivery: _Delivery) -> AssetResponder:
        """Return the package's responder, built the first time it is asked for."""
        responder = self._responders.get(delivery.name)
        if responder is None:
            package = delivery.package
            gate = (
                await self._manifest_locator.get(delivery.name)
                if package.manifest is not None
                else AllowList(package.allow)
            )
            responder = AssetResponder(delivery.directory, gate, CachePolicy(package.cache))
            self._responders[delivery.name] = responder
        return responder


@final
class _MountedResponse(Response):
    """Hands the request to a package's responder, as a mount at the package's prefix would.

    The prefix moves into the root path, so the responder reads the path
    after it.
    """

    def __init__(self, responder: AssetResponder, mount_path: str) -> None:
        super().__init__()
        self._responder = responder
        self._mount_path = mount_path

    @override
    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        root_path = cast("str", scope.get("root_path", ""))  # ASGI: the path the app is served at
        await self._responder({**scope, "root_path": root_path + self._mount_path}, receive, send)


def _route_path(server_params: Mapping[str, object]) -> str | None:
    """Return the path asked for after the path the application is served at.

    ``None`` when no server described the request's path.
    """
    path = server_params.get("path")
    if not isinstance(path, str):
        return None
    root_path = server_params.get("root_path")
    if isinstance(root_path, str) and root_path and path.startswith(f"{root_path}/"):
        return path.removeprefix(root_path)
    return path
