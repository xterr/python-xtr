"""How much the server asks to learn about the authenticator."""

from __future__ import annotations

import pytest

from xtr_security_webauthn.attestation_conveyance_preference import AttestationConveyancePreference


@pytest.mark.parametrize(
    ("member", "value"),
    [
        (AttestationConveyancePreference.NONE, "none"),
        (AttestationConveyancePreference.INDIRECT, "indirect"),
        (AttestationConveyancePreference.DIRECT, "direct"),
        (AttestationConveyancePreference.ENTERPRISE, "enterprise"),
    ],
)
def test_each_member_is_written_as_webauthn_names_it(
    member: AttestationConveyancePreference, value: str
) -> None:
    assert member.value == value
    assert AttestationConveyancePreference(value) is member


def test_it_has_no_other_member() -> None:
    assert len(AttestationConveyancePreference) == 4
