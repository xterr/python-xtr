"""The client data carries the challenge the options issued."""

from __future__ import annotations

import pytest

from tests.support.ceremonies import (
    CHALLENGE,
    USER_HANDLE,
    creation_context,
    record_of,
    request_context,
)
from tests.support.virtual_authenticator import VirtualAuthenticator
from xtr_security_webauthn.ceremony_step.check_challenge import CheckChallenge
from xtr_security_webauthn.exception import AuthenticatorResponseVerificationError


def test_the_challenge_issued_passes() -> None:
    document, _ = VirtualAuthenticator().create(CHALLENGE, USER_HANDLE)

    CheckChallenge().process(creation_context(document))


def test_another_challenge_is_refused() -> None:
    authenticator = VirtualAuthenticator()
    _, credential = authenticator.create(CHALLENGE, USER_HANDLE)
    document = authenticator.get(credential, b"\x09" * 32)

    with pytest.raises(AuthenticatorResponseVerificationError):
        CheckChallenge().process(request_context(document, record_of(credential)))
