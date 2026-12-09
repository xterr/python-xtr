"""The credential answers for the user the ceremony is about, and for no other."""

from __future__ import annotations

import pytest

from tests.support.ceremonies import CHALLENGE, USER_HANDLE, record_of, request_context
from tests.support.virtual_authenticator import VirtualAuthenticator
from xtr_security_webauthn.ceremony_step.check_user_handle import CheckUserHandle
from xtr_security_webauthn.exception import InvalidUserHandleError

_OTHER = b"\x09" * 32


def test_a_usernameless_sign_in_naming_the_records_user_passes() -> None:
    authenticator = VirtualAuthenticator()
    _, credential = authenticator.create(CHALLENGE, USER_HANDLE)

    context = request_context(authenticator.get(credential, CHALLENGE), record_of(credential))

    CheckUserHandle().process(context)


def test_a_usernameless_sign_in_naming_no_user_is_refused() -> None:
    authenticator = VirtualAuthenticator()
    _, credential = authenticator.create(CHALLENGE, USER_HANDLE)
    document = authenticator.get(credential, CHALLENGE, omit_user_handle=True)

    with pytest.raises(InvalidUserHandleError):
        CheckUserHandle().process(request_context(document, record_of(credential)))


def test_a_usernameless_sign_in_naming_another_user_is_refused() -> None:
    authenticator = VirtualAuthenticator()
    _, credential = authenticator.create(CHALLENGE, USER_HANDLE)
    document = authenticator.get(credential, CHALLENGE, user_handle=_OTHER)

    with pytest.raises(InvalidUserHandleError):
        CheckUserHandle().process(request_context(document, record_of(credential)))


@pytest.mark.parametrize("omit", [False, True])
def test_a_username_first_sign_in_of_the_records_user_passes(omit: bool) -> None:
    authenticator = VirtualAuthenticator()
    _, credential = authenticator.create(CHALLENGE, USER_HANDLE)
    document = authenticator.get(credential, CHALLENGE, omit_user_handle=omit)

    context = request_context(document, record_of(credential), user_handle=USER_HANDLE)

    CheckUserHandle().process(context)


def test_a_username_first_sign_in_with_another_users_credential_is_refused() -> None:
    authenticator = VirtualAuthenticator()
    _, credential = authenticator.create(CHALLENGE, USER_HANDLE)
    document = authenticator.get(credential, CHALLENGE, omit_user_handle=True)

    with pytest.raises(InvalidUserHandleError):
        CheckUserHandle().process(
            request_context(document, record_of(credential), user_handle=_OTHER)
        )


def test_a_username_first_sign_in_whose_response_names_another_user_is_refused() -> None:
    authenticator = VirtualAuthenticator()
    _, credential = authenticator.create(CHALLENGE, USER_HANDLE)
    document = authenticator.get(credential, CHALLENGE, user_handle=_OTHER)

    with pytest.raises(InvalidUserHandleError):
        CheckUserHandle().process(
            request_context(document, record_of(credential), user_handle=USER_HANDLE)
        )
