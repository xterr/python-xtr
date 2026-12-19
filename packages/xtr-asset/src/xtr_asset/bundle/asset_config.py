"""Configuration for :class:`~xtr_asset.bundle.asset_bundle.AssetBundle`."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field

from xtr_asset.exception import InvalidConfigurationError

from .package_config import PackageConfig

__all__ = ["AssetConfig"]


def _no_packages() -> dict[str, PackageConfig]:
    return {}


@dataclass(frozen=True, slots=True)
class AssetConfig:
    """The asset packages of an application, and where it is served from outside a request.

    With no package configured, every path resolves through a default package
    that leaves it unversioned at the application's root. One package becomes
    the default; with several, ``default_package`` names it.

    ```python
    AssetConfig(
        packages={
            "app": PackageConfig(
                manifest="%kernel.project_dir%/frontend/dist/.vite/manifest.json",
                url_prefix="/build",
            ),
            "cdn": PackageConfig(base_urls=("https://cdn.example.com",)),
        },
        default_package="app",
    )
    ```

    Attributes:
        packages: Each package by the name a template asks for it with.
        default_package: The package a path naming none belongs to; ``None``
            picks the only package, when there is just one.
        cli_base_path: The path the application is served under, for URLs
            built with no request to read it from — a console command, a
            worker, an email rendered in the background.
        cli_secure: Whether the application is served over HTTPS, for those
            same URLs.
    """

    packages: Mapping[str, PackageConfig] = field(default_factory=_no_packages)
    default_package: str | None = None
    cli_base_path: str = ""
    cli_secure: bool = False

    def __post_init__(self) -> None:
        """Refuse a default package that is not configured.

        Raises:
            InvalidConfigurationError: When ``default_package`` names no
                package.
        """
        if self.default_package is not None and self.default_package not in self.packages:
            known = ", ".join(f'"{name}"' for name in self.packages) or "none"
            raise InvalidConfigurationError(
                "default_package",
                f'no package is named "{self.default_package}"; the packages are {known}',
            )
