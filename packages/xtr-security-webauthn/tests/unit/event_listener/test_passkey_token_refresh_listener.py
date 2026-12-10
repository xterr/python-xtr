"""Signing a session out once the passkey it signed in with is removed."""

from __future__ import annotations

from typing import TYPE_CHECKING, cast, final

import pytest
from xtr_security_core.exception import BadCredentialsError
from xtr_security_core.user.in_memory_user import InMemoryUser
from xtr_security_http.authenticator.token.post_authentication_token import (
    PostAuthenticationToken,
)
from xtr_security_http.event.check_refreshed_user_event import CheckRefreshedUserEvent
from xtr_security_http.util import base64url

from tests.support.locators import OneServiceLocator
from tests.support.records import CREDENTIAL_ID, HANDLE, a_credential_record
from xtr_security_webauthn.authentication.token.webauthn_token_attributes import (
    WebauthnTokenAttributes,
)
from xtr_security_webauthn.event_listener.passkey_token_refresh_listener import (
    PasskeyTokenRefreshListener,
)
from xtr_security_webauthn.repository import in_memory

if TYPE_CHECKING:
    from xtr_security_webauthn.model.credential_record_interface import CredentialRecordInterface
    from xtr_security_webauthn.repository.credential_record_repository_interface import (
        CredentialRecordRepositoryInterface,
    )

pytestmark = pytest.mark.anyio


@final
class _Unreachable:
    """A store whose every lookup fails, as one unreachable does."""

    async def find_one_by_credential_id(
        self, credential_id: bytes
    ) -> CredentialRecordInterface | None:
        del credential_id
        raise ConnectionError("The store is unreachable.")


def _event(
    credential_id: object | None = None, *, changed: bool = False, user_handle: bytes = HANDLE
) -> CheckRefreshedUserEvent:
    user = InMemoryUser("ada")
    token = PostAuthenticationToken(user, "main", [])
    if credential_id is not None:
        token.set_attribute(WebauthnTokenAttributes.CREDENTIAL_ID, credential_id)
        token.set_attribute(WebauthnTokenAttributes.USER_HANDLE, base64url(user_handle))
    return CheckRefreshedUserEvent(token, user, user, changed)


def _listener(records: CredentialRecordRepositoryInterface) -> PasskeyTokenRefreshListener:
    return PasskeyTokenRefreshListener(OneServiceLocator(records).as_locator())


async def _holding_the_passkey() -> CredentialRecordRepositoryInterface:
    records = in_memory.CredentialRecordRepository()
    await records.save_credential_record(a_credential_record())
    return records


async def test_a_token_no_passkey_signed_in_is_left_as_it_was() -> None:
    locator: OneServiceLocator[CredentialRecordRepositoryInterface] = OneServiceLocator(
        in_memory.CredentialRecordRepository()
    )
    event = _event()

    await PasskeyTokenRefreshListener(locator.as_locator())(event)

    assert not event.is_user_changed()
    assert locator.asked == 0


async def test_a_session_of_a_passkey_still_held_stays_signed_in() -> None:
    event = _event(base64url(CREDENTIAL_ID))

    await _listener(await _holding_the_passkey())(event)

    assert not event.is_user_changed()
    assert event.get_exception() is None


async def test_a_verdict_given_already_is_never_cleared() -> None:
    event = _event(base64url(CREDENTIAL_ID), changed=True)

    await _listener(await _holding_the_passkey())(event)

    assert event.is_user_changed()


async def test_a_session_of_a_removed_passkey_is_signed_out() -> None:
    event = _event(base64url(CREDENTIAL_ID))

    await _listener(in_memory.CredentialRecordRepository())(event)

    assert event.is_user_changed()
    assert isinstance(event.get_exception(), BadCredentialsError)
    assert base64url(CREDENTIAL_ID) not in str(event.get_exception())


@pytest.mark.parametrize("credential_id", ["not base64url!", 7])
async def test_a_credential_id_that_does_not_read_signs_the_session_out(
    credential_id: object,
) -> None:
    event = _event(credential_id)

    await _listener(await _holding_the_passkey())(event)

    assert event.is_user_changed()


async def test_a_store_that_fails_ends_the_request_in_its_error() -> None:
    event = _event(base64url(CREDENTIAL_ID))

    with pytest.raises(ConnectionError):
        await _listener(
            cast("CredentialRecordRepositoryInterface", cast("object", _Unreachable()))
        )(event)

    assert not event.is_user_changed()


async def test_an_id_re_registered_under_another_handle_signs_the_session_out() -> None:
    records = in_memory.CredentialRecordRepository()
    await records.save_credential_record(a_credential_record(user_handle=b"\x09" * 32))
    event = _event(base64url(CREDENTIAL_ID))

    await _listener(records)(event)

    assert event.is_user_changed()
    assert isinstance(event.get_exception(), BadCredentialsError)


async def test_a_token_missing_the_handle_signs_the_session_out() -> None:
    user = InMemoryUser("ada")
    token = PostAuthenticationToken(user, "main", [])
    token.set_attribute(WebauthnTokenAttributes.CREDENTIAL_ID, base64url(CREDENTIAL_ID))
    event = CheckRefreshedUserEvent(token, user, user, user_changed=False)

    await _listener(await _holding_the_passkey())(event)

    assert event.is_user_changed()
