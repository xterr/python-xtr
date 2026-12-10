"""Whether the credential is kept on the authenticator, found without a username."""

from __future__ import annotations

import pytest

from xtr_security_webauthn.resident_key_requirement import ResidentKeyRequirement


@pytest.mark.parametrize(
    ("member", "value"),
    [
        (ResidentKeyRequirement.REQUIRED, "required"),
        (ResidentKeyRequirement.PREFERRED, "preferred"),
        (ResidentKeyRequirement.DISCOURAGED, "discouraged"),
    ],
)
def test_each_member_is_written_as_webauthn_names_it(
    member: ResidentKeyRequirement, value: str
) -> None:
    assert member.value == value
    assert ResidentKeyRequirement(value) is member


def test_it_has_no_other_member() -> None:
    assert len(ResidentKeyRequirement) == 3
