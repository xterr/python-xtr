from __future__ import annotations

import dataclasses

from xtr_gotenberg.bundle import DefaultOptionsConfig
from xtr_gotenberg.bundle._builder_options_config import BuilderOptionsConfig


def test_it_holds_no_option_of_its_own() -> None:
    assert dataclasses.fields(BuilderOptionsConfig) == ()


def test_the_defaults_of_every_builder_are_builder_options() -> None:
    defaults = DefaultOptionsConfig()
    groups = (defaults.pdf, defaults.screenshot)

    assert [
        field.name
        for group in groups
        for field in dataclasses.fields(group)
        if not isinstance(getattr(group, field.name), BuilderOptionsConfig)
    ] == []
