"""The recipe lists the package's own bundle, writes two files, and generates no secret."""

from __future__ import annotations

import ast
import importlib
import tomllib
from importlib.resources import files
from typing import Final, cast

from xtr_security_webauthn.bundle import WebauthnBundle

_RECIPE: Final = "xtr_security_webauthn.recipe"


def _manifest() -> dict[str, object]:
    """Return the manifest, read as a recipe source reads it."""
    return tomllib.loads(files(_RECIPE).joinpath("manifest.toml").read_text(encoding="utf-8"))


def _named_by(target: str) -> object:
    """Return what a ``"module:Class"`` target names, imported as the kernel imports it."""
    module, _, name = target.partition(":")
    return cast("object", getattr(importlib.import_module(module), name))


def test_the_recipe_lists_this_packages_bundle_in_every_environment() -> None:
    listed = cast("dict[str, dict[str, bool]]", _manifest()["bundles"])

    assert {_named_by(target): flags for target, flags in listed.items()} == {
        WebauthnBundle: {"all": True}
    }


def test_the_recipe_adds_each_variable_with_no_value() -> None:
    assert _manifest()["env"] == {
        "WEBAUTHN_RP_ID": "",
        "WEBAUTHN_OPTIONS_THROTTLING_SECRET": "",
        "WEBAUTHN_FAKE_CREDENTIALS_SECRET": "",
    }


def test_the_recipe_writes_the_configuration_and_the_routes_file() -> None:
    written = cast("dict[str, str]", _manifest()["files"])

    assert sorted(written) == ["config/packages/webauthn.py", "config/routes/webauthn.py"]
    for template in written.values():
        _ = ast.parse(files(_RECIPE).joinpath(template).read_text(encoding="utf-8"))
