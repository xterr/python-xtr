from __future__ import annotations

from typing import cast, final

import jinja2

from tests.support.builds import build_state, builder_of, definition_of, services_of
from xtr_jinja.bundle import EXTENSION_TAG, EnvironmentPass
from xtr_jinja.bundle._factories import jinja_environment
from xtr_jinja.extension import AbstractExtension, ExtensionInterface


@final
class _Low(AbstractExtension):
    pass


@final
class _High(AbstractExtension):
    pass


def test_every_extension_reaches_the_environment_highest_priority_first() -> None:
    state = build_state()
    services = services_of(state)
    _ = services.set(jinja_environment).set_arguments({"extension_names": [], "globals_": {}})
    _ = services.set(_Low).add_tag(EXTENSION_TAG)
    _ = services.set(_High).add_tag(EXTENSION_TAG, priority=5)

    EnvironmentPass().process(builder_of(state))

    builder = builder_of(state)
    names = cast("list[str]", definition_of(state, jinja2.Environment).arguments["extension_names"])
    assert [builder.get_alias(ExtensionInterface, name) for name in names] == [
        (_High, None),
        (_Low, None),
    ]


def test_without_an_extension_the_environment_gets_none() -> None:
    state = build_state()
    _ = (
        services_of(state)
        .set(jinja_environment)
        .set_arguments({"extension_names": ["stale"], "globals_": {}})
    )

    EnvironmentPass().process(builder_of(state))

    assert definition_of(state, jinja2.Environment).arguments["extension_names"] == []
