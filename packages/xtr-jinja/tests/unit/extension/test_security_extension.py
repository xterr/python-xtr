from __future__ import annotations

from typing import TYPE_CHECKING, final, override

import jinja2
import pytest
from xtr_dependency_injection import (
    Bundle,
    ContainerBuilder,
    Kernel,
    NoConfig,
    ServiceConfigurator,
    as_bundle,
    unit_of_work,
)
from xtr_security_core import AuthorizationCheckerInterface

from xtr_jinja.environment_factory import create_environment
from xtr_jinja.environment_options import EnvironmentOptions
from xtr_jinja.exception import JinjaRuntimeError
from xtr_jinja.extension.security_extension import SecurityExtension

if TYPE_CHECKING:
    from xtr_security_core.authorization.access_decision import AccessDecision

pytestmark = pytest.mark.anyio


@final
class _RolesChecker(AuthorizationCheckerInterface):
    """Grants the roles it was given, over any subject but ``"locked"``."""

    def __init__(self) -> None:
        self.roles: set[str] = set()

    @override
    async def is_granted(
        self,
        attribute: object,
        subject: object = None,
        access_decision: AccessDecision | None = None,
    ) -> bool:
        return attribute in self.roles and subject != "locked"


@final
@as_bundle("security_extension_checker")
class _CheckerBundle(Bundle[NoConfig]):
    """Holds one checker per unit of work, as the security bundle does."""

    @override
    def load_extension(
        self, config: NoConfig, services: ServiceConfigurator, builder: ContainerBuilder
    ) -> None:
        _ = services.set(_RolesChecker, lifetime="scoped")
        services.alias(AuthorizationCheckerInterface, _RolesChecker)


def _kernel() -> Kernel:
    return Kernel(__name__, env="test", bundles={_CheckerBundle: {"all": True}}, resources=())


async def test_it_asks_the_checker_of_the_current_unit_of_work() -> None:
    async with await _kernel().boot() as booted, unit_of_work(booted.container) as unit:
        (await unit.get(_RolesChecker)).roles.add("ROLE_ADMIN")
        granted = await SecurityExtension().is_granted("ROLE_ADMIN")
        refused = await SecurityExtension().is_granted("ROLE_ADMIN", "locked")

    assert (granted, refused) == (True, False)


async def test_each_unit_of_work_has_its_own_checker() -> None:
    async with await _kernel().boot() as booted:
        async with unit_of_work(booted.container) as unit:
            (await unit.get(_RolesChecker)).roles.add("ROLE_ADMIN")
        async with unit_of_work(booted.container):
            granted = await SecurityExtension().is_granted("ROLE_ADMIN")

    assert not granted


async def test_outside_a_unit_of_work_it_is_refused() -> None:
    with pytest.raises(JinjaRuntimeError, match="unit of work"):
        _ = await SecurityExtension().is_granted("ROLE_ADMIN")


def test_it_adds_the_is_granted_function() -> None:
    assert list(SecurityExtension().get_functions()) == ["is_granted"]


async def test_a_template_awaits_the_decision() -> None:
    environment = create_environment(
        EnvironmentOptions(), jinja2.DictLoader({}), [SecurityExtension()], {}
    )
    template = environment.from_string("{% if is_granted('ROLE_ADMIN') %}admin{% endif %}")

    async with await _kernel().boot() as booted, unit_of_work(booted.container) as unit:
        (await unit.get(_RolesChecker)).roles.add("ROLE_ADMIN")
        rendered = await template.render_async()

    assert rendered == "admin"
