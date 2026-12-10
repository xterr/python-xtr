"""The new credential's key uses an algorithm the options offered."""

from __future__ import annotations

import pytest

from tests.support.ceremonies import CHALLENGE, USER_HANDLE, creation_context, creation_options
from tests.support.virtual_authenticator import EDDSA, VirtualAuthenticator
from xtr_security_webauthn.ceremony_step.check_algorithm import CheckAlgorithm
from xtr_security_webauthn.exception import AuthenticatorResponseVerificationError


def test_an_offered_algorithm_passes() -> None:
    document, _ = VirtualAuthenticator(algorithm=EDDSA).create(CHALLENGE, USER_HANDLE)

    CheckAlgorithm().process(creation_context(document))


def test_an_algorithm_the_options_did_not_offer_is_refused() -> None:
    document, _ = VirtualAuthenticator().create(CHALLENGE, USER_HANDLE)

    with pytest.raises(AuthenticatorResponseVerificationError):
        CheckAlgorithm().process(creation_context(document, creation_options(algorithms=(EDDSA,))))
