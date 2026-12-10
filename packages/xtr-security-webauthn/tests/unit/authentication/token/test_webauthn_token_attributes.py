"""The names of the marks a passkey sign-in leaves on its token."""

from __future__ import annotations

from xtr_security_webauthn.authentication.token.webauthn_token_attributes import (
    WebauthnTokenAttributes,
)


def test_each_mark_has_a_name_of_its_own_under_the_package_prefix() -> None:
    names = [
        WebauthnTokenAttributes.CREDENTIAL_ID,
        WebauthnTokenAttributes.USER_HANDLE,
        WebauthnTokenAttributes.USER_PRESENT,
        WebauthnTokenAttributes.USER_VERIFIED,
        WebauthnTokenAttributes.BACKUP_ELIGIBLE,
        WebauthnTokenAttributes.BACKUP_STATE,
    ]

    assert len(set(names)) == len(names)
    assert all(name.startswith("webauthn_") for name in names)


def test_every_name_is_listed() -> None:
    assert WebauthnTokenAttributes.ALL == (
        WebauthnTokenAttributes.CREDENTIAL_ID,
        WebauthnTokenAttributes.USER_HANDLE,
        WebauthnTokenAttributes.USER_PRESENT,
        WebauthnTokenAttributes.USER_VERIFIED,
        WebauthnTokenAttributes.BACKUP_ELIGIBLE,
        WebauthnTokenAttributes.BACKUP_STATE,
    )
