"""``assets:check``: every manifest reads, and every file it names was built."""

from __future__ import annotations

import asyncio
from pathlib import Path
from typing import Annotated, final

from xtr_console import ConsoleStyle, ExitCode, as_command, escape
from xtr_dependency_injection import Autowire, ServiceLocator

from xtr_asset.bundle.asset_package_descriptions import AssetPackageDescriptions
from xtr_asset.exception import ManifestError, PackageNotFoundError
from xtr_asset.manifest.manifest_interface import ManifestInterface

__all__ = ["AssetsCheckCommand"]


@as_command("assets:check")
@final
class AssetsCheckCommand:
    """Checks that every manifest reads and that every file it names was built.

    A deploy step or a CI job runs it once the assets are built: a manifest not
    built, or a file a manifest names that never reached the directory the
    application hands files out of, then fails the release instead of a page.
    Nothing is checked at boot, so a missing build never stops the application
    — or this command — from starting.
    """

    __slots__ = ("_descriptions", "_manifest_locator", "_project_dir")

    def __init__(
        self,
        descriptions: AssetPackageDescriptions,
        manifest_locator: ServiceLocator[ManifestInterface],
        project_dir: Annotated[str, Autowire(param="kernel.project_dir")],
    ) -> None:
        """Check the packages of ``descriptions``, through their manifests.

        Args:
            descriptions: The configured packages.
            manifest_locator: Each package's manifest, by package name.
            project_dir: The directory a relative ``root`` is read from.
        """
        self._descriptions = descriptions
        self._manifest_locator = manifest_locator
        self._project_dir = project_dir

    async def __call__(self, io: ConsoleStyle, *, package: str | None = None) -> int:
        """Check that every manifest reads and every file it names is under the package's root.

        Args:
            io: Where the command writes.
            package: Check this package alone.
        """
        packages = self._descriptions.packages
        if package is not None:
            packages = tuple((name, config) for name, config in packages if name == package)
            if not packages:
                known = tuple(sorted(name for name, _ in self._descriptions.packages))
                io.error(escape(str(PackageNotFoundError(package, known))))
                return ExitCode.FAILURE

        problems: list[str] = []
        manifests = found = 0
        for name, config in packages:
            if config.manifest is None:
                continue
            try:
                files = await (await self._manifest_locator.get(name)).files()
            except ManifestError as error:
                problems.append(f'The "{name}" asset package: {error}')
                continue
            manifests += 1
            if config.root is not None:
                missing = await self._missing_files(
                    name, Path(self._project_dir) / config.root, files
                )
                found += len(files) - len(missing)
                problems.extend(missing)

        io.text(
            f"{manifests} manifest{'' if manifests == 1 else 's'} read, "
            f"{found} built file{'' if found == 1 else 's'} found."
        )
        if problems:
            for problem in problems:
                io.error(escape(problem))
            return ExitCode.FAILURE
        io.success("Every asset package is built.")
        return ExitCode.SUCCESS

    @staticmethod
    async def _missing_files(name: str, root: Path, files: frozenset[str]) -> list[str]:
        """Return a line for each of ``files`` that is no file under ``root``, by name."""
        return [
            f'The "{name}" asset package names "{file}", missing from "{root}": '
            "build the assets again."
            for file in sorted(files)
            if not await asyncio.to_thread((root / file).is_file)
        ]
