"""How a browser reaches an authenticator."""

from __future__ import annotations

import pytest

from xtr_security_webauthn.authenticator_transport import AuthenticatorTransport


@pytest.mark.parametrize(
    ("member", "value"),
    [
        (AuthenticatorTransport.USB, "usb"),
        (AuthenticatorTransport.NFC, "nfc"),
        (AuthenticatorTransport.BLE, "ble"),
        (AuthenticatorTransport.SMART_CARD, "smart-card"),
        (AuthenticatorTransport.HYBRID, "hybrid"),
        (AuthenticatorTransport.INTERNAL, "internal"),
    ],
)
def test_each_member_is_written_as_webauthn_names_it(
    member: AuthenticatorTransport, value: str
) -> None:
    assert member.value == value
    assert AuthenticatorTransport(value) is member


def test_it_has_no_other_member() -> None:
    assert len(AuthenticatorTransport) == 6
