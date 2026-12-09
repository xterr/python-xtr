"""The client data names the ceremony it was collected for."""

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
from xtr_security_webauthn.ceremony_step.check_client_data_collector_type import (
    CheckClientDataCollectorType,
)
from xtr_security_webauthn.exception import AuthenticatorResponseVerificationError


def test_a_registration_collected_for_a_registration_passes() -> None:
    document, _ = VirtualAuthenticator().create(CHALLENGE, USER_HANDLE)

    CheckClientDataCollectorType().process(creation_context(document))


def test_a_registration_collected_for_a_sign_in_is_refused() -> None:
    document, _ = VirtualAuthenticator().create(
        CHALLENGE, USER_HANDLE, client_data_type="webauthn.get"
    )

    with pytest.raises(AuthenticatorResponseVerificationError):
        CheckClientDataCollectorType().process(creation_context(document))


def test_a_sign_in_collected_for_a_sign_in_passes() -> None:
    authenticator = VirtualAuthenticator()
    _, credential = authenticator.create(CHALLENGE, USER_HANDLE)

    context = request_context(authenticator.get(credential, CHALLENGE), record_of(credential))

    CheckClientDataCollectorType().process(context)


def test_a_sign_in_collected_for_a_registration_is_refused() -> None:
    authenticator = VirtualAuthenticator()
    _, credential = authenticator.create(CHALLENGE, USER_HANDLE)
    document = authenticator.get(credential, CHALLENGE, client_data_type="webauthn.create")

    with pytest.raises(AuthenticatorResponseVerificationError):
        CheckClientDataCollectorType().process(request_context(document, record_of(credential)))
