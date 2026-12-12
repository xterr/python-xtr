"""The console commands, exported from one place."""

from __future__ import annotations

from xtr_security_webauthn import command


def test_every_command_is_exported() -> None:
    assert command.__all__ == [
        "ListCredentialsCommand",
        "RemoveCredentialCommand",
        "WebauthnDevAssertCommand",
        "WebauthnDevRegisterCommand",
        "WebauthnDisableCommand",
    ]
