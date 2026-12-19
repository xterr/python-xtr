"""The configured asset packages, as a service the commands and the delivery read."""

from __future__ import annotations

from dataclasses import dataclass

from .package_config import PackageConfig

__all__ = ["AssetPackageDescriptions"]


@dataclass(frozen=True, slots=True)
class AssetPackageDescriptions:
    """Every configured asset package by name, in the order the configuration gives them.

    The packages themselves answer URLs; this says how each was configured —
    which manifest it reads, which directory it hands files out of — for
    whatever checks or serves them rather than addressing them.

    Attributes:
        packages: Each package's name and configuration.
    """

    packages: tuple[tuple[str, PackageConfig], ...]
