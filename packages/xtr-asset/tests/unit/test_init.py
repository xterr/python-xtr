from __future__ import annotations

import importlib
import pkgutil
import re
import subprocess
import sys
import tomllib
from pathlib import Path
from typing import cast

import pytest

import xtr_asset

MODULES = sorted(name for _, name, _ in pkgutil.walk_packages(xtr_asset.__path__, "xtr_asset."))
PYPROJECT = Path(__file__).resolve().parents[2] / "pyproject.toml"

# The dev group installs the storage, so only a fresh interpreter that cannot import it
# shows what an application without the storage extra gets.
WITHOUT_STORAGE = """
import sys

sys.modules["xtr_storage"] = None

import xtr_asset

assert xtr_asset.StoragePackage.__name__ == "StoragePackage"
"""


def test_everything_it_advertises_can_be_reached() -> None:
    missing = [name for name in xtr_asset.__all__ if not hasattr(xtr_asset, name)]

    assert missing == []


def test_what_it_advertises_is_sorted() -> None:
    assert list(xtr_asset.__all__) == sorted(xtr_asset.__all__)


def test_it_advertises_no_name_twice() -> None:
    assert len(set(xtr_asset.__all__)) == len(xtr_asset.__all__)


@pytest.mark.parametrize("name", [name for name in xtr_asset.__all__ if name != "__version__"])
def test_every_class_it_advertises_lives_in_a_module_named_after_it(name: str) -> None:
    advertised = cast("type", getattr(xtr_asset, name))

    assert advertised.__module__.rpartition(".")[2] == re.sub(r"(?<!^)(?=[A-Z])", "_", name).lower()


@pytest.mark.skipif(not PYPROJECT.is_file(), reason="not a source checkout")
def test_the_version_it_reports_is_the_version_declared_once_in_pyproject() -> None:
    declared = cast(
        "str", tomllib.loads(PYPROJECT.read_text(encoding="utf-8"))["project"]["version"]
    )

    assert xtr_asset.__version__ == declared


def test_the_version_is_read_rather_than_written_down_a_second_time() -> None:
    source = (Path(xtr_asset.__file__)).read_text(encoding="utf-8")

    assert f'"{xtr_asset.__version__}"' not in source


def test_it_imports_without_the_storage_extra() -> None:
    completed = subprocess.run(  # noqa: S603 -- a fixed script on sys.executable, nothing untrusted
        [sys.executable, "-c", WITHOUT_STORAGE],
        capture_output=True,
        text=True,
        check=False,
    )

    assert completed.returncode == 0, completed.stderr or completed.stdout


@pytest.mark.parametrize("module", MODULES)
def test_every_module_states_what_it_exports(module: str) -> None:
    assert hasattr(importlib.import_module(module), "__all__"), module


@pytest.mark.parametrize("module", MODULES)
def test_every_module_has_a_docstring(module: str) -> None:
    assert importlib.import_module(module).__doc__, module
