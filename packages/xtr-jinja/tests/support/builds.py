"""A container build to register services into and read definitions back from, without a kernel."""

from __future__ import annotations

from typing import TYPE_CHECKING

from xtr_dependency_injection import ContainerBuilder, Origin, ServiceConfigurator
from xtr_dependency_injection.builder.service_configurator import BuildState

if TYPE_CHECKING:
    from collections.abc import Hashable

    from xtr_dependency_injection import Definition

_ORIGIN = Origin("bundle", "jinja")


def build_state() -> BuildState:
    """Return the state of a build in phase ``process``, the phase compiler passes run in."""
    state = BuildState(env="test", debug=True, bundles=("kernel", "jinja"), configs={})
    state.phase = "process"
    return state


def services_of(state: BuildState) -> ServiceConfigurator:
    return ServiceConfigurator(state, _ORIGIN)


def builder_of(state: BuildState) -> ContainerBuilder:
    return ContainerBuilder(state, _ORIGIN)


def definition_of(
    state: BuildState, service: type, qualifier: Hashable | None = None
) -> Definition:
    definition = state.store.get((service, qualifier))
    assert definition is not None, f"{service.__qualname__}[{qualifier!r}] is not registered"
    return definition
