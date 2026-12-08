"""Registering the console commands, each only while the factor it is about is offered."""

from __future__ import annotations

import pytest
from xtr_console import Application

from tests.fixtures.console_app.config import APP_ONLY_ENV
from tests.support.console import console_kernel, running
from tests.support.wiring import RecordingConfigurator, with_peers
from xtr_security_two_factor.bundle import TwoFactorBundle
from xtr_security_two_factor.bundle._command_wiring import register_commands
from xtr_security_two_factor.bundle.email_config import EmailConfig
from xtr_security_two_factor.bundle.trusted_device_config import TrustedDeviceConfig
from xtr_security_two_factor.bundle.two_factor_config import TwoFactorConfig
from xtr_security_two_factor.command._factor_stores import FactorStores

pytestmark = pytest.mark.anyio

#: Every command the package ships.
_EVERY_COMMAND = {
    "two-factor:status",
    "two-factor:disable",
    "two-factor:backup-codes:generate",
    "two-factor:trusted-devices:list",
    "two-factor:trusted-devices:forget",
    "two-factor:clear-expired",
}


def _registered(application: Application) -> set[str]:
    return {
        command.name
        for command in application.commands.commands()
        if command.name.startswith("two-factor:")
    }


async def test_with_every_factor_offered_every_command_is_registered() -> None:
    async with running(console_kernel()) as (application, _container):
        assert _registered(application) == _EVERY_COMMAND


async def test_the_commands_of_a_factor_not_offered_are_left_out() -> None:
    async with running(console_kernel(APP_ONLY_ENV)) as (application, _container):
        assert _registered(application) == {"two-factor:status", "two-factor:disable"}


@pytest.mark.parametrize(("peers", "scanned"), [((), False), (("console",), True)])
def test_the_commands_are_scanned_only_with_the_console_bundle_active(
    peers: tuple[str, ...],
    scanned: bool,
) -> None:
    services = RecordingConfigurator()

    TwoFactorBundle().load_extension(
        TwoFactorConfig(),
        services.as_configurator(),
        with_peers(*peers),
    )

    commands = [module for module in services.loaded if ".command." in module]
    assert bool(commands) is scanned


def test_the_status_reads_only_the_stores_of_the_factors_kept() -> None:
    services = RecordingConfigurator()

    register_commands(
        services.as_configurator(),
        TwoFactorConfig(trusted_device=TrustedDeviceConfig(enabled=True)),
    )
    factory = services.registered(FactorStores, None).provider

    assert set(factory.__annotations__) == {"trusted_device_repository", "return"}
    assert services.loaded == [
        "xtr_security_two_factor.command.two_factor_status_command",
        "xtr_security_two_factor.command.two_factor_disable_command",
        "xtr_security_two_factor.command.list_trusted_devices_command",
        "xtr_security_two_factor.command.forget_trusted_devices_command",
        "xtr_security_two_factor.command.clear_expired_command",
    ]


def test_codes_by_email_alone_bring_the_sweep_and_the_addresses_to_the_status() -> None:
    services = RecordingConfigurator()

    register_commands(
        services.as_configurator(),
        TwoFactorConfig(email=EmailConfig(enabled=True)),
    )
    factory = services.registered(FactorStores, None).provider

    assert set(factory.__annotations__) == {
        "email_credential_repository",
        "email_auth_code_repository",
        "return",
    }
    assert services.loaded[-1] == "xtr_security_two_factor.command.clear_expired_command"
    assert "xtr_security_two_factor.command.list_trusted_devices_command" not in services.loaded
