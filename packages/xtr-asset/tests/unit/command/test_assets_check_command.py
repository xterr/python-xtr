"""``assets:check``: every manifest reads, and every file it names was built."""

from __future__ import annotations

import asyncio
from typing import TYPE_CHECKING

import pytest
from xtr_console import ExitCode

from tests.support.console_kernel import build, console_kernel, running
from xtr_asset.bundle import AssetConfig, PackageConfig

if TYPE_CHECKING:
    from collections.abc import Sequence
    from pathlib import Path

pytestmark = pytest.mark.anyio

_APP = PackageConfig(
    manifest="dist/.vite/manifest.json", root="dist", url_prefix="/build", cache="immutable"
)


async def _run(
    project_dir: Path, packages: dict[str, PackageConfig], args: Sequence[str] = ()
) -> tuple[int, str]:
    """Run ``assets:check`` with ``args`` in an application configuring ``packages``."""
    kernel = console_kernel(project_dir, AssetConfig(packages=packages))
    async with running(kernel, "assets:check") as tester:
        code = await tester.execute(args)
    return code, tester.display


async def test_a_whole_build_passes(tmp_path: Path) -> None:
    _ = build(tmp_path)

    code, _ = await _run(tmp_path, {"app": _APP})

    assert code == ExitCode.SUCCESS


async def test_a_whole_build_is_counted(tmp_path: Path) -> None:
    _ = build(tmp_path)

    _, display = await _run(tmp_path, {"app": _APP})

    assert "1 manifest read, 8 built files found" in display


async def test_a_manifest_not_built_fails_naming_the_package(tmp_path: Path) -> None:
    code, display = await _run(tmp_path, {"app": _APP})

    assert code == ExitCode.FAILURE
    assert 'The "app" asset package: Cannot read the manifest' in display


async def test_an_invalid_manifest_fails(tmp_path: Path) -> None:
    dist = build(tmp_path)
    _ = await asyncio.to_thread((dist / ".vite" / "manifest.json").write_text, "[]")

    code, _ = await _run(tmp_path, {"app": _APP})

    assert code == ExitCode.FAILURE


async def test_a_file_missing_from_the_build_fails_naming_it(tmp_path: Path) -> None:
    dist = build(tmp_path)
    await asyncio.to_thread((dist / "assets" / "vendor-C3.js").unlink)

    code, display = await _run(tmp_path, {"app": _APP})

    assert code == ExitCode.FAILURE
    assert 'The "app" asset package names "assets/vendor-C3.js"' in display


async def test_the_files_of_a_package_without_a_root_are_left_unchecked(tmp_path: Path) -> None:
    dist = build(tmp_path)
    await asyncio.to_thread((dist / "assets" / "vendor-C3.js").unlink)

    code, display = await _run(
        tmp_path, {"app": PackageConfig(manifest="dist/.vite/manifest.json")}
    )

    assert code == ExitCode.SUCCESS
    assert "1 manifest read, 0 built files found" in display


async def test_a_package_option_checks_that_package_alone(tmp_path: Path) -> None:
    _ = build(tmp_path)
    broken = PackageConfig(manifest="nowhere/manifest.json")

    code, _ = await _run(tmp_path, {"app": _APP, "broken": broken}, ["--package", "app"])

    assert code == ExitCode.SUCCESS


async def test_every_package_is_checked_without_the_option(tmp_path: Path) -> None:
    _ = build(tmp_path)
    broken = PackageConfig(manifest="nowhere/manifest.json")

    code, display = await _run(tmp_path, {"app": _APP, "broken": broken})

    assert code == ExitCode.FAILURE
    assert 'The "broken" asset package' in display


async def test_an_unknown_package_fails_naming_the_known_ones(tmp_path: Path) -> None:
    _ = build(tmp_path)

    code, display = await _run(tmp_path, {"app": _APP}, ["--package", "ap"])

    assert code == ExitCode.FAILURE
    assert 'Asset package "ap" not found. Known packages: "app".' in display


async def test_no_package_passes(tmp_path: Path) -> None:
    code, display = await _run(tmp_path, {})

    assert code == ExitCode.SUCCESS
    assert "0 manifests read, 0 built files found" in display
