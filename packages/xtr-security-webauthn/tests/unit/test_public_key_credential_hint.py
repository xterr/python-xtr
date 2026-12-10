"""Which kind of authenticator the browser should offer first."""

from __future__ import annotations

import pytest

from xtr_security_webauthn.public_key_credential_hint import PublicKeyCredentialHint


@pytest.mark.parametrize(
    ("member", "value"),
    [
        (PublicKeyCredentialHint.SECURITY_KEY, "security-key"),
        (PublicKeyCredentialHint.CLIENT_DEVICE, "client-device"),
        (PublicKeyCredentialHint.HYBRID, "hybrid"),
    ],
)
def test_each_member_is_written_as_webauthn_names_it(
    member: PublicKeyCredentialHint, value: str
) -> None:
    assert member.value == value
    assert PublicKeyCredentialHint(value) is member


def test_it_has_no_other_member() -> None:
    assert len(PublicKeyCredentialHint) == 3
