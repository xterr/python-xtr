"""``debug:assets``: how each package is configured, and where a path resolves."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest
from xtr_console import ExitCode

from tests.support.console_kernel import build, console_kernel, running
from xtr_asset.bundle import AssetConfig, PackageConfig

if TYPE_CHECKING:
    from collections.abc import Sequence
    from pathlib import Path

pytestmark = pytest.mark.anyio

_CONFIG = AssetConfig(
    packages={
        "app": PackageConfig(
            manifest="dist/.vite/manifest.json",
            root="dist",
            url_prefix="/build",
            cache="immutable",
            dev_server="http://localhost:5173",
        ),
        "cdn": PackageConfig(version="v42", base_urls=("https://cdn.example.com",)),
        "plain": PackageConfig(),
    },
    default_package="app",
)


async def _run(project_dir: Path, args: Sequence[str] = ()) -> tuple[int, str]:
    """Run ``debug:assets`` with ``args`` in an application with a built package and a CDN one."""
    _ = build(project_dir)
    async with running(console_kernel(project_dir, _CONFIG), "debug:assets") as tester:
        code = await tester.execute(args)
    return code, tester.display


def _row(display: str, name: str) -> list[str]:
    """Return the cells of the table row whose first cell starts with ``name``."""
    rows = (
        [cell.strip() for cell in line.split("│")[1:-1]]
        for line in display.splitlines()
        if line.startswith("│")
    )
    return next(row for row in rows if row[0].split()[0] == name)


async def test_a_package_served_under_a_path_is_listed_with_its_settings(tmp_path: Path) -> None:
    code, display = await _run(tmp_path)

    assert code == ExitCode.SUCCESS
    assert _row(display, "app") == [
        "app (default)",
        "path",
        "/build",
        "dist/.vite/manifest.json (vite)",
        "immutable",
        "http://localhost:5173",
    ]


async def test_a_package_on_other_hosts_is_listed_with_them(tmp_path: Path) -> None:
    _, display = await _run(tmp_path)

    assert _row(display, "cdn") == ["cdn", "url", "https://cdn.example.com", "-", "-", "-"]


async def test_a_package_at_the_root_is_listed_under_it(tmp_path: Path) -> None:
    _, display = await _run(tmp_path)

    assert _row(display, "plain") == ["plain", "path", "/", "-", "-", "-"]


async def test_a_path_is_resolved_in_every_package(tmp_path: Path) -> None:
    code, display = await _run(tmp_path, ["src/main.ts"])

    assert code == ExitCode.SUCCESS
    assert _row(display, "app") == ["app", "/build/assets/main-A1.js"]
    assert _row(display, "cdn") == ["cdn", "https://cdn.example.com/src/main.ts?v42"]


async def test_a_misspelt_path_shows_the_close_names(tmp_path: Path) -> None:
    _, display = await _run(tmp_path, ["src/mian.ts"])

    assert 'Did you mean one of these? "src/main.ts"' in display


async def test_a_path_no_package_resolves_fails(tmp_path: Path) -> None:
    config = AssetConfig(packages={"app": PackageConfig(manifest="dist/.vite/manifest.json")})
    _ = build(tmp_path)
    async with running(console_kernel(tmp_path, config), "debug:assets") as tester:
        code = await tester.execute(["src/mian.ts"])

    assert code == ExitCode.FAILURE


async def test_no_package_says_so(tmp_path: Path) -> None:
    async with running(console_kernel(tmp_path, AssetConfig()), "debug:assets") as tester:
        code = await tester.execute([])

    assert code == ExitCode.SUCCESS
    assert "No asset package is configured" in tester.display
