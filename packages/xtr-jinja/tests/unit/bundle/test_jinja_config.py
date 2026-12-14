from __future__ import annotations

from typing import cast, final

import pytest

from xtr_jinja.bundle import JinjaConfig
from xtr_jinja.exception import LogicError


@final
class _Deciding:
    def decide(self, name: str | None) -> bool:
        return name is None

    def __call__(self, name: str | None) -> bool:
        return name is None


@final
class _Undecided:
    pass


def test_it_is_built_with_no_arguments() -> None:
    config = JinjaConfig()

    assert config.default_path == "%kernel.project_dir%/templates"
    assert config.cache is True
    assert config.debug is None


def test_a_cache_that_is_neither_a_switch_nor_a_directory_is_refused() -> None:
    with pytest.raises(LogicError, match="cache"):
        # Neither a bool nor a string: what an untyped configuration could hand it.
        _ = JinjaConfig(cache=cast("bool", cast("object", 123)))


def test_an_empty_cache_directory_is_refused() -> None:
    with pytest.raises(LogicError, match="cache"):
        _ = JinjaConfig(cache="")


def test_a_cache_directory_is_accepted() -> None:
    assert JinjaConfig(cache="/var/cache/templates").cache == "/var/cache/templates"


def test_an_empty_default_path_is_refused() -> None:
    with pytest.raises(LogicError, match="default_path"):
        _ = JinjaConfig(default_path="")


def test_an_autoescape_service_answers_through_the_method_named() -> None:
    config = JinjaConfig(autoescape_service=_Deciding, autoescape_service_method="decide")

    assert config.autoescape_service is _Deciding


def test_an_autoescape_service_is_called_by_default() -> None:
    assert JinjaConfig(autoescape_service=_Deciding).autoescape_service_method == "__call__"


def test_an_autoescape_service_without_the_method_is_refused() -> None:
    with pytest.raises(LogicError, match="autoescape_service_method"):
        _ = JinjaConfig(autoescape_service=_Undecided)
