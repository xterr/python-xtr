"""The recipe lists the package's own bundle and adds the variable the scoped client reads."""

from __future__ import annotations

import importlib
import tomllib
from importlib.resources import files
from typing import Final, cast

from xtr_gotenberg.bundle import GotenbergBundle

_RECIPE: Final = "xtr_gotenberg.recipe"


def _manifest() -> dict[str, object]:
    """Return the manifest, read as a recipe source reads it."""
    return tomllib.loads(files(_RECIPE).joinpath("manifest.toml").read_text(encoding="utf-8"))


def _named_by(target: str) -> object:
    """Return what a ``"module:Class"`` target names, imported as the kernel imports it."""
    module, _, name = target.partition(":")
    return cast("object", getattr(importlib.import_module(module), name))


def test_the_recipe_lists_this_package_s_bundle_in_every_environment() -> None:
    listed = cast("dict[str, dict[str, bool]]", _manifest()["bundles"])

    assert {_named_by(target): flags for target, flags in listed.items()} == {
        GotenbergBundle: {"all": True}
    }


def test_the_recipe_points_gotenberg_dsn_at_a_server_on_this_machine() -> None:
    assert _manifest()["env"] == {"GOTENBERG_DSN": "http://localhost:3000"}
