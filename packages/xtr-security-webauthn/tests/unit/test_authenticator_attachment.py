"""Whether an authenticator is part of the device or carried apart from it."""

from __future__ import annotations

import pytest

from xtr_security_webauthn.authenticator_attachment import AuthenticatorAttachment


@pytest.mark.parametrize(
    ("member", "value"),
    [
        (AuthenticatorAttachment.PLATFORM, "platform"),
        (AuthenticatorAttachment.CROSS_PLATFORM, "cross-platform"),
    ],
)
def test_each_member_is_written_as_webauthn_names_it(
    member: AuthenticatorAttachment, value: str
) -> None:
    assert member.value == value
    assert AuthenticatorAttachment(value) is member


def test_it_has_no_other_member() -> None:
    assert len(AuthenticatorAttachment) == 2
