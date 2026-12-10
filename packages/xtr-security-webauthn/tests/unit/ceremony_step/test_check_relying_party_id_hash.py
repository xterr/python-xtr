"""The authenticator data is bound to the relying party the options name."""

from __future__ import annotations

import pytest

from tests.support.ceremonies import (
    CHALLENGE,
    USER_HANDLE,
    creation_context,
    record_of,
    request_context,
    request_options,
)
from tests.support.virtual_authenticator import VirtualAuthenticator
from xtr_security_webauthn.ceremony_step.check_relying_party_id_hash import (
    CheckRelyingPartyIdHash,
)
from xtr_security_webauthn.exception import AuthenticatorResponseVerificationError


def test_the_options_rp_id_passes() -> None:
    document, _ = VirtualAuthenticator().create(CHALLENGE, USER_HANDLE)

    CheckRelyingPartyIdHash().process(creation_context(document))


def test_another_rp_id_is_refused() -> None:
    document, _ = VirtualAuthenticator().create(CHALLENGE, USER_HANDLE, rp_id="evil.test")

    with pytest.raises(AuthenticatorResponseVerificationError):
        CheckRelyingPartyIdHash().process(creation_context(document))


def test_a_sign_in_whose_options_name_no_rp_id_is_refused() -> None:
    authenticator = VirtualAuthenticator()
    _, credential = authenticator.create(CHALLENGE, USER_HANDLE)
    context = request_context(
        authenticator.get(credential, CHALLENGE), record_of(credential), request_options(rp_id=None)
    )

    with pytest.raises(AuthenticatorResponseVerificationError):
        CheckRelyingPartyIdHash().process(context)
