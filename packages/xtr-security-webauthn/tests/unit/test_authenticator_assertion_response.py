"""What an authenticator answered a sign-in with, as the browser sent it."""

from __future__ import annotations

import pytest

from xtr_security_webauthn.authenticator_assertion_response import AuthenticatorAssertionResponse
from xtr_security_webauthn.exception import InvalidDataError

_MEMBERS: dict[str, object] = {
    "clientDataJSON": "eyJ9",
    "authenticatorData": "AAEC",
    "signature": "MEU",
}


def test_it_reads_every_member_it_keeps() -> None:
    response = AuthenticatorAssertionResponse.from_json({**_MEMBERS, "userHandle": "AQI"})

    assert response == AuthenticatorAssertionResponse(
        client_data_json=b'{"}',
        authenticator_data=b"\x00\x01\x02",
        signature=b"0E",
        user_handle=b"\x01\x02",
    )


@pytest.mark.parametrize("user_handle", [None, ""])
def test_an_absent_or_empty_user_handle_reads_as_none(user_handle: str | None) -> None:
    response = AuthenticatorAssertionResponse.from_json({**_MEMBERS, "userHandle": user_handle})

    assert response.user_handle is None


@pytest.mark.parametrize("missing", ["clientDataJSON", "authenticatorData", "signature"])
def test_a_response_missing_a_member_it_needs_is_refused(missing: str) -> None:
    members = {name: value for name, value in _MEMBERS.items() if name != missing}

    with pytest.raises(InvalidDataError):
        _ = AuthenticatorAssertionResponse.from_json(members)
