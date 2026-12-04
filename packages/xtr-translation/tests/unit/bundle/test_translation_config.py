"""Unit tests for :class:`xtr_translation.bundle.TranslationConfig` and its parts."""

from __future__ import annotations

import pytest

from xtr_translation.bundle import (
    GlobalParameterConfig,
    ProviderConfig,
    PseudoLocalizationConfig,
    TranslationConfig,
)
from xtr_translation.exception import InvalidArgumentError


def test_it_builds_with_no_argument() -> None:
    config = TranslationConfig()

    assert config.enabled
    assert config.default_path == "%kernel.project_dir%/translations"
    assert config.cache_dir == "%kernel.cache_dir%/translations"
    assert not config.pseudo_localization.enabled


@pytest.mark.parametrize(
    "parameter",
    [GlobalParameterConfig(), GlobalParameterConfig(value="v", message="m")],
)
def test_a_global_parameter_must_be_a_value_or_a_message(parameter: GlobalParameterConfig) -> None:
    with pytest.raises(InvalidArgumentError, match=r'globals\["x"\]'):
        _ = TranslationConfig(globals={"x": parameter})


def test_a_global_parameter_may_be_a_string_a_value_or_a_message() -> None:
    config = TranslationConfig(
        globals={
            "a": "text",
            "b": GlobalParameterConfig(value=3),
            "c": GlobalParameterConfig(message="site.name", domain="app"),
        }
    )

    assert set(config.globals) == {"a", "b", "c"}


def test_a_provider_must_name_its_dsn() -> None:
    with pytest.raises(InvalidArgumentError, match=r'providers\["crowd"\]\.dsn'):
        _ = TranslationConfig(providers={"crowd": ProviderConfig(dsn="")})


def test_pseudo_localization_refuses_to_shrink_translations() -> None:
    with pytest.raises(InvalidArgumentError, match="expansion_factor"):
        _ = PseudoLocalizationConfig(expansion_factor=0.5)
