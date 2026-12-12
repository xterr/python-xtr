"""Registering the console commands, only with the console bundle active — the dev ones in dev."""

from __future__ import annotations

import pytest

from tests.support.wiring import RecordingBuilder, RecordingConfigurator
from xtr_security_webauthn.bundle import WebauthnBundle, WebauthnConfig
from xtr_security_webauthn.bundle._command_wiring import register_commands

_COMMANDS = [
    "xtr_security_webauthn.command.list_credentials_command",
    "xtr_security_webauthn.command.remove_credential_command",
    "xtr_security_webauthn.command.webauthn_disable_command",
]

_DEV_COMMANDS = [
    "xtr_security_webauthn.command.webauthn_dev_register_command",
    "xtr_security_webauthn.command.webauthn_dev_assert_command",
]


def _builder(*bundles: str, environment: str = "prod") -> RecordingBuilder:
    builder = RecordingBuilder(*bundles)
    builder.set_parameter("kernel.environment", environment)
    return builder


def _loaded_by_the_bundle(*bundles: str, environment: str = "prod") -> list[str]:
    configurator = RecordingConfigurator()
    builder = _builder(*bundles, environment=environment)

    WebauthnBundle().load_extension(
        WebauthnConfig(), configurator.as_configurator(), builder.as_builder()
    )

    return [module for module in configurator.loaded if ".command." in module]


@pytest.mark.parametrize("environment", ["prod", "test", "staging"])
def test_outside_dev_every_command_but_the_dev_ones_is_scanned(environment: str) -> None:
    configurator = RecordingConfigurator()

    register_commands(
        configurator.as_configurator(), _builder(environment=environment).as_builder()
    )

    assert configurator.loaded == _COMMANDS


def test_in_dev_the_dev_commands_are_scanned_too() -> None:
    configurator = RecordingConfigurator()

    register_commands(configurator.as_configurator(), _builder(environment="dev").as_builder())

    assert configurator.loaded == _COMMANDS + _DEV_COMMANDS


def test_the_bundle_scans_the_commands_with_the_console_bundle_active() -> None:
    assert _loaded_by_the_bundle("console") == _COMMANDS


def test_the_bundle_scans_the_dev_commands_in_dev() -> None:
    assert _loaded_by_the_bundle("console", environment="dev") == _COMMANDS + _DEV_COMMANDS


def test_the_bundle_scans_no_command_without_the_console_bundle() -> None:
    assert _loaded_by_the_bundle(environment="dev") == []
