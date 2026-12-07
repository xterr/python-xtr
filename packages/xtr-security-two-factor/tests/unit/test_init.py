"""The package root advertises what it exports, and every module says what it is."""

from __future__ import annotations

import importlib
import pkgutil
import tomllib
from pathlib import Path
from typing import cast

import pytest

import xtr_security_two_factor

MODULES = sorted(
    name
    for _, name, _ in pkgutil.walk_packages(
        xtr_security_two_factor.__path__,
        "xtr_security_two_factor.",
    )
)
PYPROJECT = Path(__file__).resolve().parents[2] / "pyproject.toml"


def test_everything_it_advertises_can_be_reached() -> None:
    missing = [
        name
        for name in xtr_security_two_factor.__all__
        if not hasattr(xtr_security_two_factor, name)
    ]

    assert missing == []


def test_what_it_advertises_is_sorted() -> None:
    assert list(xtr_security_two_factor.__all__) == sorted(xtr_security_two_factor.__all__)


def test_it_advertises_no_name_twice() -> None:
    assert len(set(xtr_security_two_factor.__all__)) == len(xtr_security_two_factor.__all__)


def test_the_version_it_reports_is_the_version_declared_once_in_pyproject() -> None:
    data = cast(
        "dict[str, dict[str, object]]",
        tomllib.loads(PYPROJECT.read_text(encoding="utf-8")),
    )

    assert xtr_security_two_factor.__version__ == data["project"]["version"]


@pytest.mark.parametrize("module", MODULES)
def test_every_module_states_what_it_exports(module: str) -> None:
    assert hasattr(importlib.import_module(module), "__all__"), module


@pytest.mark.parametrize("module", MODULES)
def test_every_module_has_a_docstring(module: str) -> None:
    assert importlib.import_module(module).__doc__, module
