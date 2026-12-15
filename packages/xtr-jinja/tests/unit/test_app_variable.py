from __future__ import annotations

from contextlib import asynccontextmanager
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
from xtr_security_core import (
    InMemoryUser,
    TokenStorage,
    TokenStorageInterface,
    UsernamePasswordToken,
)

from xtr_jinja.app_variable import AppVariable
from xtr_jinja.exception import JinjaRuntimeError

if TYPE_CHECKING:
    from collections.abc import AsyncGenerator

pytestmark = pytest.mark.anyio


@final
@as_bundle("app_variable_token_storage")
class _TokenStorageBundle(Bundle[NoConfig]):
    """Holds one token per unit of work, as the security bundle does."""

    @override
    def load_extension(
        self,
        config: NoConfig,
        services: ServiceConfigurator,
        builder: ContainerBuilder,
    ) -> None:
        del config, builder
        _ = services.set(TokenStorage, lifetime="scoped")
        services.alias(TokenStorageInterface, TokenStorage)


@asynccontextmanager
async def _unit_of_work() -> AsyncGenerator[TokenStorageInterface]:
    """Open a unit of work and yield the token storage it holds."""
    kernel = Kernel(
        __name__, env="test", bundles={_TokenStorageBundle: {"all": True}}, resources=()
    )
    async with await kernel.boot() as booted, unit_of_work(booted.container) as unit:
        yield await unit.get(TokenStorageInterface)


def _alice() -> UsernamePasswordToken:
    return UsernamePasswordToken(InMemoryUser("alice"), "main")


def _secured() -> AppVariable:
    return AppVariable("prod", debug=False, security=True)


def test_it_names_the_environment_the_application_runs_in() -> None:
    assert AppVariable("prod", debug=False).environment == "prod"


def test_it_tells_whether_the_application_runs_in_debug_mode() -> None:
    assert AppVariable("dev", debug=True).debug


def test_the_user_without_security_names_the_package_to_install() -> None:
    with pytest.raises(JinjaRuntimeError, match="xtr-security"):
        _ = AppVariable("prod", debug=False).user


def test_the_token_without_security_names_the_package_to_install() -> None:
    with pytest.raises(JinjaRuntimeError, match="xtr-security"):
        _ = AppVariable("prod", debug=False).token


def test_the_user_outside_a_unit_of_work_is_refused() -> None:
    with pytest.raises(JinjaRuntimeError, match="unit of work"):
        _ = _secured().user


def test_the_token_outside_a_unit_of_work_is_refused() -> None:
    with pytest.raises(JinjaRuntimeError, match="unit of work"):
        _ = _secured().token


async def test_the_token_is_the_one_the_current_unit_of_work_holds() -> None:
    token = _alice()

    async with _unit_of_work() as storage:
        storage.set_token(token)
        read = await _secured().token

    assert read is token


async def test_the_user_is_the_one_the_current_token_names() -> None:
    token = _alice()

    async with _unit_of_work() as storage:
        storage.set_token(token)
        user = await _secured().user

    assert user is token.get_user()


async def test_there_is_no_user_before_authentication() -> None:
    async with _unit_of_work():
        user = await _secured().user

    assert user is None


async def test_a_template_renders_the_user_of_the_current_unit_of_work() -> None:
    template = jinja2.Environment(enable_async=True, autoescape=True).from_string(
        "{{ app.user }} via {{ app.token.get_firewall_name() }}"
    )

    async with _unit_of_work() as storage:
        storage.set_token(_alice())
        rendered = await template.render_async(app=_secured())

    assert rendered == "alice via main"
