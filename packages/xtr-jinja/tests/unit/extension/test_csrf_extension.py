from __future__ import annotations

from typing import final, override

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
from xtr_security_csrf import CsrfToken, CsrfTokenManagerInterface

from xtr_jinja.environment_factory import create_environment
from xtr_jinja.environment_options import EnvironmentOptions
from xtr_jinja.exception import JinjaRuntimeError
from xtr_jinja.extension.csrf_extension import CsrfExtension

pytestmark = pytest.mark.anyio


@final
class _CountingManager(CsrfTokenManagerInterface):
    """Mints ``<id>-<n>``, counting the tokens it minted in its unit of work."""

    def __init__(self) -> None:
        self.minted = 0

    @override
    async def get_token(self, token_id: str) -> CsrfToken:
        self.minted += 1
        return CsrfToken(token_id, f"{token_id}-{self.minted}")

    @override
    async def refresh_token(self, token_id: str) -> CsrfToken:
        return await self.get_token(token_id)

    @override
    async def remove_token(self, token_id: str) -> str | None:
        return None

    @override
    async def is_token_valid(self, token: CsrfToken) -> bool:
        return True


@final
@as_bundle("csrf_extension_manager")
class _ManagerBundle(Bundle[NoConfig]):
    """Holds one manager per unit of work, as the security bundle does."""

    @override
    def load_extension(
        self, config: NoConfig, services: ServiceConfigurator, builder: ContainerBuilder
    ) -> None:
        _ = services.set(_CountingManager, lifetime="scoped")
        services.alias(CsrfTokenManagerInterface, _CountingManager)


def _kernel() -> Kernel:
    return Kernel(__name__, env="test", bundles={_ManagerBundle: {"all": True}}, resources=())


async def test_it_writes_the_value_the_manager_of_the_current_unit_of_work_mints() -> None:
    async with await _kernel().boot() as booted:
        async with unit_of_work(booted.container):
            first = await CsrfExtension().get_csrf_token("form")
        async with unit_of_work(booted.container):
            second = await CsrfExtension().get_csrf_token("form")

    assert (first, second) == ("form-1", "form-1")


async def test_outside_a_unit_of_work_it_is_refused() -> None:
    with pytest.raises(JinjaRuntimeError, match="unit of work"):
        _ = await CsrfExtension().get_csrf_token("form")


def test_it_adds_the_csrf_token_function() -> None:
    assert list(CsrfExtension().get_functions()) == ["csrf_token"]


async def test_a_template_awaits_the_token() -> None:
    environment = create_environment(
        EnvironmentOptions(), jinja2.DictLoader({}), [CsrfExtension()], {}
    )
    template = environment.from_string("<input value='{{ csrf_token('login') }}'>")

    async with await _kernel().boot() as booted, unit_of_work(booted.container):
        rendered = await template.render_async()

    assert rendered == "<input value='login-1'>"
