"""``debug:assets``: how each asset package is configured, and where a path resolves."""

from __future__ import annotations

from typing import final

from xtr_console import ConsoleStyle, ExitCode, as_command, escape

from xtr_asset.bundle.asset_package_descriptions import AssetPackageDescriptions
from xtr_asset.bundle.package_config import PackageConfig
from xtr_asset.exception import AssetError
from xtr_asset.packages import Packages

__all__ = ["DebugAssetsCommand"]

_UNSET = "-"


@as_command("debug:assets")
@final
class DebugAssetsCommand:
    """Shows every asset package, or the URL a path resolves to in each."""

    __slots__ = ("_descriptions", "_packages")

    def __init__(self, descriptions: AssetPackageDescriptions, packages: Packages) -> None:
        """Show the packages of ``descriptions``, resolving paths through ``packages``.

        Args:
            descriptions: The configured packages.
            packages: The registry resolving a path in each of them.
        """
        self._descriptions = descriptions
        self._packages = packages

    async def __call__(self, io: ConsoleStyle, path: str | None = None) -> int:
        """List every asset package, or the URL of a path in each.

        The [green]debug:assets[/green] command lists every asset package: how it is placed,
        the manifest it reads, how its files are kept by browsers and its dev server.

        The URL of a path in every package:  [green]<script> debug:assets src/main.ts[/green]

        Args:
            io: Where the command writes.
            path: A path to resolve in every package instead.
        """
        packages = self._descriptions.packages
        if not packages:
            io.note("No asset package is configured.")
            return ExitCode.SUCCESS
        if path is None:
            default = self._packages.default_package_name
            io.table(
                ["Package", "Kind", "Prefix or base URLs", "Manifest", "Cache", "Dev server"],
                [_described(name, config, default=name == default) for name, config in packages],
            )
            return ExitCode.SUCCESS

        rows: list[list[str]] = []
        resolved = False
        for name, _ in packages:
            try:
                url = await self._packages.url(path, name)
            except AssetError as error:
                rows.append([escape(name), escape(str(error))])
            else:
                resolved = True
                rows.append([escape(name), escape(url)])
        io.table(["Package", f"URL of {escape(path)}"], rows)
        return ExitCode.SUCCESS if resolved else ExitCode.FAILURE


def _described(name: str, config: PackageConfig, *, default: bool) -> list[str]:
    """Return the table row of the package ``name``."""
    if config.storage is not None:
        kind, placed = "storage", config.storage
    elif config.base_urls:
        kind, placed = "url", ", ".join(config.base_urls)
    else:
        kind, placed = "path", config.url_prefix or "/"
    manifest = (
        _UNSET if config.manifest is None else f"{config.manifest} ({config.manifest_format})"
    )
    cells = (
        f"{name} (default)" if default else name,
        kind,
        placed,
        manifest,
        _UNSET if config.root is None else config.cache,
        config.dev_server or _UNSET,
    )
    return [escape(cell) for cell in cells]
