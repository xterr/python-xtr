"""Registering the console commands, and only with the console bundle active."""

from __future__ import annotations

from tests.support.wiring import RecordingBuilder, RecordingConfigurator
from xtr_security_webauthn.bundle import WebauthnBundle, WebauthnConfig
from xtr_security_webauthn.bundle._command_wiring import register_commands

_COMMANDS = [
    "xtr_security_webauthn.command.list_credentials_command",
    "xtr_security_webauthn.command.remove_credential_command",
    "xtr_security_webauthn.command.webauthn_disable_command",
]


def _loaded_by_the_bundle(*bundles: str) -> list[str]:
    configurator = RecordingConfigurator()
    builder = RecordingBuilder(*bundles)

    WebauthnBundle().load_extension(
        WebauthnConfig(), configurator.as_configurator(), builder.as_builder()
    )

    return [module for module in configurator.loaded if ".command." in module]


def test_every_command_module_is_scanned() -> None:
    configurator = RecordingConfigurator()

    register_commands(configurator.as_configurator())

    assert configurator.loaded == _COMMANDS


def test_the_bundle_scans_the_commands_with_the_console_bundle_active() -> None:
    assert _loaded_by_the_bundle("console") == _COMMANDS


def test_the_bundle_scans_no_command_without_the_console_bundle() -> None:
    assert _loaded_by_the_bundle() == []
