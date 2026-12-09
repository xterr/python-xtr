"""The passkey sign-in of a firewall without a login page: an entry point only standing in."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING, cast

import pytest
from xtr_http_foundation import MemorySessionStorage, Session
from xtr_http_kernel.bridge import ResponseFactory
from xtr_http_message import ServerRequest
from xtr_security_core.exception import BadCredentialsError
from xtr_security_core.user.in_memory_user import InMemoryUser
from xtr_security_http import HttpUtils
from xtr_security_http.authenticator.token.post_authentication_token import (
    PostAuthenticationToken,
)
from xtr_security_http.entry_point.fallback_authentication_entry_point_interface import (
    FallbackAuthenticationEntryPointInterface,
)

from tests.support.locators import OneServiceLocator
from tests.support.sessions import in_a_session
from xtr_security_webauthn.authenticator._assertion_lookup import AssertionLookup
from xtr_security_webauthn.authenticator.fallback_webauthn_authenticator import (
    FallbackWebauthnAuthenticator,
)
from xtr_security_webauthn.authenticator.webauthn_authenticator import WebauthnAuthenticator
from xtr_security_webauthn.ceremony_step._assertion_signature_verifier import (
    AssertionSignatureVerifier,
)
from xtr_security_webauthn.fake_credential.simple_fake_credential_generator import (
    SimpleFakeCredentialGenerator,
)
from xtr_security_webauthn.options_storage.session_options_storage import SessionOptionsStorage
from xtr_security_webauthn.repository import in_memory

if TYPE_CHECKING:
    from xtr_http_message_contracts import ResponseInterface

    from xtr_security_webauthn.options_storage.options_storage_interface import (
        OptionsStorageInterface,
    )

pytestmark = pytest.mark.anyio


def _authenticator() -> FallbackWebauthnAuthenticator:
    lookup = AssertionLookup(
        OneServiceLocator(in_memory.CredentialRecordRepository()).as_locator(),
        OneServiceLocator(in_memory.PublicKeyCredentialUserEntityRepository()).as_locator(),
        OneServiceLocator(SimpleFakeCredentialGenerator(None)).as_locator(),
        AssertionSignatureVerifier(),
    )
    storage = cast("OptionsStorageInterface", SessionOptionsStorage())
    return FallbackWebauthnAuthenticator(
        HttpUtils(ResponseFactory()),
        ResponseFactory(),
        lookup,
        OneServiceLocator(storage).as_locator(),
        firewall_name="main",
        check_path="/login/passkey/check",
        login_path=None,
        realm="default",
    )


def _account() -> ServerRequest:
    return ServerRequest("GET", "https://testserver/account")


async def _document(response: ResponseInterface) -> object:
    return cast("object", json.loads(await response.get_body().get_contents()))


async def test_an_unauthenticated_request_is_answered_401_in_json() -> None:
    response = await _authenticator().start(_account())

    assert response.get_status_code() == 401
    assert await _document(response) == {"error": "authentication_required"}


async def test_no_cache_keeps_the_answer() -> None:
    response = await _authenticator().start(_account())

    assert response.get_header_line("Cache-Control") == "no-store"


async def test_the_error_that_started_it_changes_nothing_in_the_answer() -> None:
    response = await _authenticator().start(_account(), BadCredentialsError("Refused."))

    assert response.get_status_code() == 401
    assert await _document(response) == {"error": "authentication_required"}


async def test_a_re_authentication_is_answered_the_same_with_no_page_to_send_to() -> None:
    request = in_a_session(Session(MemorySessionStorage()))
    token = PostAuthenticationToken(InMemoryUser("ada"), "main", [])

    response = await _authenticator().start_re_authentication(request, token)

    assert response.get_status_code() == 401
    assert await _document(response) == {"error": "authentication_required"}


def test_it_stands_in_as_the_firewalls_fallback_entry_point() -> None:
    authenticator = _authenticator()

    assert isinstance(authenticator, FallbackAuthenticationEntryPointInterface)
    assert isinstance(authenticator, WebauthnAuthenticator)
