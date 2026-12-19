"""The configuration the recipe writes boots, and so does its Vite package once uncommented."""

from __future__ import annotations

import re
import sys
from importlib.resources import files
from typing import TYPE_CHECKING

import pytest
from xtr_dependency_injection import Kernel

from xtr_asset import ManifestError, Packages
from xtr_asset.bundle import AssetBundle, AssetConfig

if TYPE_CHECKING:
    from pathlib import Path

pytestmark = pytest.mark.anyio

_COMMENTED = re.compile(r"^(?P<indent>\s*)# ", re.MULTILINE)


def _written(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, package: str, source: str) -> Kernel:
    """Write ``source`` as ``package``'s ``config/asset.py`` and return its kernel."""
    application = tmp_path / package
    (application / "config").mkdir(parents=True)
    _ = (application / "__init__.py").write_text("", encoding="utf-8")
    _ = (application / "config" / "__init__.py").write_text("", encoding="utf-8")
    _ = (application / "config" / "asset.py").write_text(source, encoding="utf-8")
    monkeypatch.setattr(sys, "path", [str(tmp_path), *sys.path])
    return Kernel(package, env="test", bundles={AssetBundle: {"all": True}})


def _template() -> str:
    return files("xtr_asset").joinpath("recipe/files/config/asset.py.tmpl").read_text()


async def test_the_written_configuration_names_no_package(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    kernel = _written(tmp_path, monkeypatch, "recipe_app", _template())

    async with await kernel.boot() as booted:
        config = await booted.container.get(AssetConfig)
        url = await (await booted.container.get(Packages)).url("app.css")

    assert (dict(config.packages), url) == ({}, "/app.css")


async def test_the_vite_package_uncommented_boots_before_anything_was_built(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    source = _COMMENTED.sub(r"\g<indent>", _template())
    kernel = _written(tmp_path, monkeypatch, "recipe_app_vite", source)

    async with await kernel.boot() as booted:
        packages = await booted.container.get(Packages)
        with pytest.raises(ManifestError) as caught:
            _ = await packages.url("src/main.ts")

    path = caught.value.path
    assert path is not None
    assert path.parts[-4:] == ("frontend", "dist", ".vite", "manifest.json")
