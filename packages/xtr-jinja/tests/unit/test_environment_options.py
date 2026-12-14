from __future__ import annotations

import dataclasses

import pytest

from xtr_jinja.environment_options import EnvironmentOptions
from xtr_jinja.file_extension_escaping_strategy import FileExtensionEscapingStrategy


def test_templates_compile_to_coroutines_by_default() -> None:
    assert EnvironmentOptions().enable_async


def test_escaping_follows_the_template_file_name_by_default() -> None:
    assert EnvironmentOptions().autoescape is FileExtensionEscapingStrategy.guess


def test_nothing_is_cached_on_disk_by_default() -> None:
    assert EnvironmentOptions().cache_dir is None


def test_no_engine_extension_is_loaded_by_default() -> None:
    assert EnvironmentOptions().extensions == ()


def test_profiling_is_off_by_default() -> None:
    assert not EnvironmentOptions().profiling


def test_options_cannot_be_changed_once_built() -> None:
    options = EnvironmentOptions()

    with pytest.raises(dataclasses.FrozenInstanceError):
        # The checkers refuse the assignment too; the runtime refusing it is the point.
        options.debug = True  # pyright: ignore[reportAttributeAccessIssue]  # ty: ignore[invalid-assignment]
