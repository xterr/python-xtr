from __future__ import annotations

from typing import cast

import jinja2
import pytest

from tests.support.builds import build_state, builder_of, definition_of, services_of
from xtr_jinja.bundle import LOADER_TAG, LoaderPass
from xtr_jinja.bundle._factories import chain_loader
from xtr_jinja.exception import LogicError
from xtr_jinja.loader import FilesystemLoader


def _filesystem_loader() -> FilesystemLoader:
    return FilesystemLoader()


def _dict_loader() -> jinja2.DictLoader:
    return jinja2.DictLoader({})


def _function_loader() -> jinja2.FunctionLoader:
    return jinja2.FunctionLoader(lambda _name: None)


def test_a_single_loader_is_the_one_templates_are_read_from() -> None:
    state = build_state()
    services = services_of(state)
    _ = services.set(chain_loader).set_argument("loader_names", [])
    _ = services.set(_filesystem_loader).add_tag(LOADER_TAG, priority=0)

    LoaderPass().process(builder_of(state))

    assert builder_of(state).get_alias(jinja2.BaseLoader) == (FilesystemLoader, None)


def test_several_loaders_are_chained_highest_priority_first() -> None:
    state = build_state()
    services = services_of(state)
    _ = services.set(chain_loader).set_argument("loader_names", [])
    _ = services.set(_filesystem_loader).add_tag(LOADER_TAG, priority=0)
    _ = services.set(_dict_loader).add_tag(LOADER_TAG, priority=10)
    _ = services.set(_function_loader).add_tag(LOADER_TAG, priority=-5)

    LoaderPass().process(builder_of(state))

    builder = builder_of(state)
    names = cast("list[str]", definition_of(state, jinja2.ChoiceLoader).arguments["loader_names"])
    chained = [builder.get_alias(jinja2.BaseLoader, name) for name in names]
    assert chained == [
        (jinja2.DictLoader, None),
        (FilesystemLoader, None),
        (jinja2.FunctionLoader, None),
    ]
    assert builder.get_alias(jinja2.BaseLoader) == (jinja2.ChoiceLoader, None)


def test_without_a_loader_the_build_fails_naming_the_tag() -> None:
    state = build_state()
    _ = services_of(state).set(chain_loader).set_argument("loader_names", [])

    with pytest.raises(LogicError, match=LOADER_TAG):
        LoaderPass().process(builder_of(state))
