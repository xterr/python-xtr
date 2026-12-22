"""The wrapper of an application's login handler takes the lifetime of the handler it wraps."""

from __future__ import annotations

from typing import TYPE_CHECKING, final

import pytest
from xtr_dependency_injection import ContainerBuilder, Origin
from xtr_dependency_injection.builder.service_configurator import BuildState

from xtr_security.bundle.follow_login_handler_lifetime_pass import FollowLoginHandlerLifetimePass
from xtr_security.factory.login_handlers import LOGIN_HANDLER_TAG

if TYPE_CHECKING:
    from xtr_dependency_injection.builder.definition import Lifetime


@final
class _Handler:
    """An application's own handler."""


@final
class _Wrapper:
    """The wrapper the bundle registers around it."""


@final
class _Untagged:
    """A service no login wraps a handler with."""


def _builder() -> ContainerBuilder:
    state = BuildState(env="test", debug=False, bundles=("security",), configs={})
    state.phase = "process"
    return ContainerBuilder(state, Origin("bundle", "security"))


def _wrapper_of(builder: ContainerBuilder, handler: type) -> None:
    _ = builder.register(_Wrapper, qualifier="main#json_login_success_handler").add_tag(
        LOGIN_HANDLER_TAG, service=handler
    )


@pytest.mark.parametrize("lifetime", ["singleton", "scoped", "transient"])
def test_the_wrapper_takes_the_handler_s_lifetime(lifetime: Lifetime) -> None:
    builder = _builder()
    _ = builder.register(_Handler, lifetime=lifetime)
    _wrapper_of(builder, _Handler)

    FollowLoginHandlerLifetimePass().process(builder)

    assert builder.get_definition(_Wrapper, "main#json_login_success_handler").lifetime == lifetime


def test_a_handler_named_by_an_alias_lends_the_lifetime_of_the_service_it_points_at() -> None:
    builder = _builder()
    _ = builder.register(_Handler, qualifier="per_request", lifetime="scoped")
    builder.set_alias(_Untagged, _Handler, target_qualifier="per_request")
    _wrapper_of(builder, _Untagged)

    FollowLoginHandlerLifetimePass().process(builder)

    assert builder.get_definition(_Wrapper, "main#json_login_success_handler").lifetime == "scoped"


def test_a_wrapper_of_an_unregistered_handler_is_left_for_the_compiler_to_refuse() -> None:
    builder = _builder()
    _wrapper_of(builder, _Handler)

    FollowLoginHandlerLifetimePass().process(builder)

    assert builder.get_definition(_Wrapper, "main#json_login_success_handler").lifetime == (
        "singleton"
    )


def test_a_service_without_the_tag_keeps_its_own_lifetime() -> None:
    builder = _builder()
    _ = builder.register(_Handler, lifetime="scoped")
    _ = builder.register(_Untagged)

    FollowLoginHandlerLifetimePass().process(builder)

    assert builder.get_definition(_Untagged).lifetime == "singleton"
