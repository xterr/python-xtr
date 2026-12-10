"""Whether the authenticator must check who holds it."""

from __future__ import annotations

import pytest

from xtr_security_webauthn.user_verification_requirement import UserVerificationRequirement


@pytest.mark.parametrize(
    ("member", "value"),
    [
        (UserVerificationRequirement.REQUIRED, "required"),
        (UserVerificationRequirement.PREFERRED, "preferred"),
        (UserVerificationRequirement.DISCOURAGED, "discouraged"),
    ],
)
def test_each_member_is_written_as_webauthn_names_it(
    member: UserVerificationRequirement, value: str
) -> None:
    assert member.value == value
    assert UserVerificationRequirement(value) is member


def test_it_has_no_other_member() -> None:
    assert len(UserVerificationRequirement) == 3
