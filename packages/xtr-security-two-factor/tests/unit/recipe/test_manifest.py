"""The recipe shipped in the package lists the package's own bundle, and generates no secret."""

from __future__ import annotations

import importlib
import tomllib
from importlib.resources import files
from typing import cast

from xtr_security_two_factor.bundle import TwoFactorBundle

_RECIPE = "xtr_security_two_factor.recipe"


def _manifest() -> dict[str, object]:
    """Return the manifest, read as a recipe source reads it."""
    return tomllib.loads(files(_RECIPE).joinpath("manifest.toml").read_text(encoding="utf-8"))


def _listed() -> dict[str, dict[str, bool]]:
    """Return the manifest's bundle targets, each mapped to its environment flags."""
    return cast("dict[str, dict[str, bool]]", _manifest()["bundles"])


def _named_by(target: str) -> object:
    """Return what a ``"module:Class"`` target names, imported as the kernel imports it."""
    module, _, name = target.partition(":")
    return cast("object", getattr(importlib.import_module(module), name))


def test_the_recipe_lists_this_packages_bundle_in_every_environment() -> None:
    listed = {_named_by(target): flags for target, flags in _listed().items()}

    assert listed == {TwoFactorBundle: {"all": True}}


def test_the_recipe_adds_each_secret_with_no_value() -> None:
    variables = cast("dict[str, str]", _manifest()["env"])

    assert variables == {
        "TWO_FACTOR_ENCRYPTION_KEY": "",
        "TWO_FACTOR_TRUSTED_DEVICE_SECRET": "",
        "TWO_FACTOR_THROTTLING_SECRET": "",
        "TWO_FACTOR_EMAIL_SECRET": "",
    }
