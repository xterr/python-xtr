"""Steps 1 and 2 of a passkey sign-in: the assertion posted, and the options it answers."""

from __future__ import annotations

import datetime
import json
from typing import TYPE_CHECKING, cast

import pytest
from xtr_cache import ArrayAdapter
from xtr_clock import MockClock
from xtr_http_message import ServerRequest
from xtr_lock import InMemoryStore, LockFactory
from xtr_security_core.exception import BadCredentialsError

from tests.support.ceremonies import CHALLENGE, USER_HANDLE, creation_options, request_options
from tests.support.locators import OneServiceLocator
from tests.support.virtual_authenticator import VirtualAuthenticator
from xtr_security_webauthn.authenticator._posted_assertion import posted_assertion, taken_options
from xtr_security_webauthn.exception import AuthenticatorResponseVerificationError
from xtr_security_webauthn.options_storage.cache_options_storage import CacheOptionsStorage
from xtr_security_webauthn.options_storage.options_item import OptionsItem
from xtr_security_webauthn.public_key_credential import PublicKeyCredential

if TYPE_CHECKING:
    from xtr_security_webauthn.options_storage.options_storage_interface import (
        OptionsStorageInterface,
    )

pytestmark = pytest.mark.anyio

_ISSUED_AT = datetime.datetime(2026, 3, 1, 12, tzinfo=datetime.UTC)
_LOGIN = "firewall:main:login"


def _request(body: bytes = b"{}", media_type: str = "application/json") -> ServerRequest:
    return ServerRequest(
        "POST", "https://testserver/login/passkey/check", {"Content-Type": media_type}, body
    )


def _assertion(client_data_json: bytes | None = None) -> dict[str, object]:
    authenticator = VirtualAuthenticator()
    _, credential = authenticator.create(CHALLENGE, USER_HANDLE)
    return authenticator.get(credential, CHALLENGE, client_data_json=client_data_json)


def _storage() -> CacheOptionsStorage:
    clock = MockClock(_ISSUED_AT + datetime.timedelta(seconds=10))
    return CacheOptionsStorage(ArrayAdapter(clock=clock), LockFactory(InMemoryStore()), clock=clock)


async def _waiting(item: OptionsItem | None) -> OneServiceLocator[OptionsStorageInterface]:
    storage = _storage()
    if item is not None:
        await storage.store(_request(), item)
    return OneServiceLocator(cast("OptionsStorageInterface", storage))


async def test_a_credential_posted_as_json_is_read() -> None:
    document = _assertion()

    credential = await posted_assertion(_request(json.dumps(document).encode()))

    assert credential.id == document["id"]


async def test_the_media_types_parameters_are_left_out_of_the_match() -> None:
    document = _assertion()
    body = json.dumps(document).encode()

    credential = await posted_assertion(_request(body, "Application/JSON; charset=utf-8"))

    assert credential.id == document["id"]


@pytest.mark.parametrize(
    "media_type",
    ["text/plain", "application/x-www-form-urlencoded", "application/vnd.api+json", ""],
)
async def test_a_body_that_is_not_exactly_json_is_refused(media_type: str) -> None:
    with pytest.raises(BadCredentialsError):
        _ = await posted_assertion(_request(json.dumps(_assertion()).encode(), media_type))


@pytest.mark.parametrize("body", [b'{"id": 1}', b"not json", b"[]"])
async def test_a_body_holding_no_credential_is_refused(body: bytes) -> None:
    with pytest.raises(BadCredentialsError):
        _ = await posted_assertion(_request(body))


async def test_the_options_the_assertion_signed_are_handed_back() -> None:
    credential = PublicKeyCredential.from_json(_assertion())
    item = OptionsItem.issue(request_options(), _LOGIN, issued_at=_ISSUED_AT)

    taken = await taken_options((await _waiting(item)).as_locator(), _request(), credential, _LOGIN)

    assert taken.options.challenge == CHALLENGE
    assert taken.scope == _LOGIN


async def test_a_credential_carrying_no_assertion_is_refused_before_the_storage_is_asked() -> None:
    document, _ = VirtualAuthenticator().create(CHALLENGE, USER_HANDLE)
    locator = await _waiting(None)

    with pytest.raises(BadCredentialsError, match="no assertion"):
        _ = await taken_options(
            locator.as_locator(), _request(), PublicKeyCredential.from_json(document), _LOGIN
        )

    assert locator.asked == 0


async def test_client_data_that_does_not_read_is_refused_before_the_storage_is_asked() -> None:
    credential = PublicKeyCredential.from_json(_assertion(b"not json"))
    locator = await _waiting(None)

    with pytest.raises(AuthenticatorResponseVerificationError):
        _ = await taken_options(locator.as_locator(), _request(), credential, _LOGIN)

    assert locator.asked == 0


async def test_an_assertion_answering_no_options_waiting_is_refused() -> None:
    credential = PublicKeyCredential.from_json(_assertion())

    with pytest.raises(BadCredentialsError, match="No options"):
        _ = await taken_options((await _waiting(None)).as_locator(), _request(), credential, _LOGIN)


@pytest.mark.parametrize(
    "item",
    [
        OptionsItem.issue(request_options(), "firewall:admin:login", issued_at=_ISSUED_AT),
        OptionsItem.issue(creation_options(), _LOGIN, issued_at=_ISSUED_AT),
    ],
    ids=["another-firewall", "a-registration"],
)
async def test_options_of_another_sign_in_are_refused(item: OptionsItem) -> None:
    credential = PublicKeyCredential.from_json(_assertion())

    with pytest.raises(BadCredentialsError, match="No options"):
        _ = await taken_options((await _waiting(item)).as_locator(), _request(), credential, _LOGIN)


async def test_options_refused_are_taken_all_the_same() -> None:
    credential = PublicKeyCredential.from_json(_assertion())
    storage = _storage()
    item = OptionsItem.issue(request_options(), "firewall:admin:login", issued_at=_ISSUED_AT)
    await storage.store(_request(), item)
    locator = OneServiceLocator(cast("OptionsStorageInterface", storage)).as_locator()

    with pytest.raises(BadCredentialsError):
        _ = await taken_options(locator, _request(), credential, _LOGIN)

    assert await storage.take(_request(), CHALLENGE) is None
