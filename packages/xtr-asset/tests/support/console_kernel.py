"""A console application over the asset bundle, in a project of its own, to run commands in."""

from __future__ import annotations

import shutil
from contextlib import asynccontextmanager
from types import ModuleType
from typing import TYPE_CHECKING, override

from xtr_console import Application, CommandTester
from xtr_console.bundle import ConsoleBundle
from xtr_dependency_injection import Bundle, ContainerBuilder, Kernel, as_bundle

from tests.support.dist import DIST
from tests.support.manifests import VITE_MANIFEST
from xtr_asset.bundle import AssetBundle, AssetConfig

if TYPE_CHECKING:
    from collections.abc import AsyncGenerator
    from pathlib import Path

__all__ = ["BUILT_FILES", "build", "console_kernel", "running"]

BUILT_FILES = (
    "assets/lazy-D4.js",
    "assets/logo-E5.svg",
    "assets/main-A1.css",
    "assets/main-A1.js",
    "assets/shared-B2.css",
    "assets/shared-B2.js",
    "assets/style-F6.css",
    "assets/vendor-C3.js",
)
"""Every file the Vite manifest fixture names."""


def build(project_dir: Path) -> Path:
    """Write a whole build of the Vite manifest fixture under ``project_dir/dist``.

    Returns:
        The build's directory: its manifest is ``.vite/manifest.json`` in it.
    """
    dist = project_dir / "dist"
    _ = shutil.copytree(DIST, dist)
    for file in BUILT_FILES:
        (dist / file).touch()
    (dist / ".vite").mkdir()
    _ = shutil.copyfile(VITE_MANIFEST, dist / ".vite" / "manifest.json")
    return dist


def console_kernel(project_dir: Path, config: AssetConfig) -> Kernel:
    """A kernel of the asset and console bundles whose project is ``project_dir``.

    The asset bundle is configured with ``config``; the kernel's cache is written
    under ``project_dir/var``, never in the checkout.
    """

    @as_bundle("asset_test")
    class Configuring(Bundle):
        @override
        def prepend_extension(self, builder: ContainerBuilder) -> None:
            builder.prepend_extension_config(AssetConfig, lambda _: config)

    _ = (project_dir / "pyproject.toml").write_text("", encoding="utf-8")
    package = ModuleType("asset_app")
    package.__file__ = str(project_dir / "asset_app" / "__init__.py")
    return Kernel(
        package,
        env="test",
        bundles={
            AssetBundle: {"all": True},
            ConsoleBundle: {"all": True},
            Configuring: {"all": True},
        },
        resources=(),
    )


@asynccontextmanager
async def running(kernel: Kernel, command: str) -> AsyncGenerator[CommandTester]:
    """Boot ``kernel`` and hand over a tester running ``command`` in it, wide enough for paths."""
    async with await kernel.boot() as booted:
        yield CommandTester(await booted.container.get(Application), command, width=400)
