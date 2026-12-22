"""The authenticator a firewall signs a user in with a passkey through."""

from __future__ import annotations

import datetime
import json
from typing import TYPE_CHECKING, cast, final

import pytest
from xtr_cache import ArrayAdapter
from xtr_clock import MockClock
from xtr_http_foundation import MemorySessionStorage, Session
from xtr_http_kernel.bridge import ResponseFactory
from xtr_http_message import ServerRequest
from xtr_lock import InMemoryStore, LockFactory
from xtr_security_core.exception import BadCredentialsError
from xtr_security_core.user.in_memory_user import InMemoryUser
from xtr_security_http import HttpUtils
from xtr_security_http.authenticator.passport.badge.remember_me_badge import RememberMeBadge
from xtr_security_http.authenticator.token.post_authentication_token import (
    PostAuthenticationToken,
)
from xtr_security_http.entry_point.fallback_authentication_entry_point_interface import (
    FallbackAuthenticationEntryPointInterface,
)
from xtr_security_http.security_request_attributes import SecurityRequestAttributes
from xtr_security_http.util import get_target_path, save_target_path

from tests.support.ceremonies import (
    CHALLENGE,
    USER_HANDLE,
    creation_options,
    record_of,
    request_options,
)
from tests.support.locators import OneServiceLocator
from tests.support.records import a_user_entity
from tests.support.sessions import in_a_session
from tests.support.virtual_authenticator import VirtualAuthenticator
from xtr_security_webauthn.authentication.token.webauthn_token_attributes import (
    WebauthnTokenAttributes,
)
from xtr_security_webauthn.authenticator._assertion_lookup import AssertionLookup
from xtr_security_webauthn.authenticator.fallback_webauthn_authenticator import (
    FallbackWebauthnAuthenticator,
)
from xtr_security_webauthn.authenticator.passport.credentials.webauthn_credentials import (
    WebauthnCredentials,
)
from xtr_security_webauthn.authenticator.webauthn_authenticator import WebauthnAuthenticator
from xtr_security_webauthn.ceremony_step._assertion_signature_verifier import (
    AssertionSignatureVerifier,
)
from xtr_security_webauthn.exception import UnknownCredentialError
from xtr_security_webauthn.fake_credential.simple_fake_credential_generator import (
    SimpleFakeCredentialGenerator,
)
from xtr_security_webauthn.options_storage.cache_options_storage import CacheOptionsStorage
from xtr_security_webauthn.options_storage.options_item import OptionsItem
from xtr_security_webauthn.repository import in_memory

if TYPE_CHECKING:
    from xtr_http_message_contracts import ResponseInterface, ServerRequestInterface
    from xtr_security_core.authentication.token.token_interface import TokenInterface
    from xtr_security_http.authentication.authentication_success_handler_interface import (
        AuthenticationSuccessHandlerInterface,
    )

    from xtr_security_webauthn.model.credential_record_interface import CredentialRecordInterface
    from xtr_security_webauthn.options_storage.options_storage_interface import (
        OptionsStorageInterface,
    )
    from xtr_security_webauthn.repository.credential_record_repository_interface import (
        CredentialRecordRepositoryInterface,
    )

pytestmark = pytest.mark.anyio

_ISSUED_AT = datetime.datetime(2026, 3, 1, 12, tzinfo=datetime.UTC)
_NOW = _ISSUED_AT + datetime.timedelta(seconds=10)
_CHECK = "https://testserver/login/passkey/check"
_LOGIN = "firewall:main:login"


@final
class _Bench:
    """A passkey registered in a store, options waiting, and the authenticator over them."""

    def __init__(self, scope: str | None = _LOGIN) -> None:
        self.authenticator = VirtualAuthenticator()
        _, self.credential = self.authenticator.create(CHALLENGE, USER_HANDLE)
        self.records = in_memory.CredentialRecordRepository()
        self.entities = in_memory.PublicKeyCredentialUserEntityRepository()
        self.lookups = 0
        clock = MockClock(_NOW)
        self.storage = CacheOptionsStorage(
            ArrayAdapter(clock=clock), LockFactory(InMemoryStore()), clock=clock
        )
        self.scope = scope

    async def prepare(self) -> _Bench:
        await self.records.save_credential_record(record_of(self.credential))
        assert await self.entities.save_user_entity(a_user_entity(user_handle=USER_HANDLE))
        if self.scope is not None:
            options = request_options() if self.scope.endswith(":login") else creation_options()
            item = OptionsItem.issue(options, self.scope, issued_at=_ISSUED_AT)
            await self.storage.store(self.request(), item)
        return self

    async def find_one_by_credential_id(
        self, credential_id: bytes
    ) -> CredentialRecordInterface | None:
        self.lookups += 1
        return await self.records.find_one_by_credential_id(credential_id)

    def request(self, body: bytes = b"{}", media_type: str = "application/json") -> ServerRequest:
        return ServerRequest("POST", _CHECK, {"Content-Type": media_type}, body)

    def posted(self, media_type: str = "application/json") -> ServerRequest:
        document = self.authenticator.get(self.credential, CHALLENGE)
        return self.request(json.dumps(document).encode(), media_type)

    def signed_in(
        self,
        *,
        login_path: str | None = None,
        remember_me: bool = False,
        default_target_path: str = "/",
        always_use_default_target_path: bool = False,
        success_answer: AuthenticationSuccessHandlerInterface | None = None,
    ) -> WebauthnAuthenticator:
        counting = cast("CredentialRecordRepositoryInterface", cast("object", self))
        lookup = AssertionLookup(
            OneServiceLocator(counting).as_locator(),
            OneServiceLocator(self.entities).as_locator(),
            OneServiceLocator(SimpleFakeCredentialGenerator(None)).as_locator(),
            AssertionSignatureVerifier(),
        )
        storage = cast("OptionsStorageInterface", self.storage)
        kind = WebauthnAuthenticator if login_path is not None else FallbackWebauthnAuthenticator
        return kind(
            HttpUtils(ResponseFactory()),
            ResponseFactory(),
            lookup,
            OneServiceLocator(storage).as_locator(),
            firewall_name="main",
            check_path="/login/passkey/check",
            login_path=login_path,
            realm="default",
            remember_me=remember_me,
            default_target_path=default_target_path,
            always_use_default_target_path=always_use_default_target_path,
            success_answer=success_answer,
        )


async def _document(response: ResponseInterface | None) -> object:
    assert response is not None
    return cast("object", json.loads(await response.get_body().get_contents()))


def _token() -> PostAuthenticationToken:
    return PostAuthenticationToken(InMemoryUser("ada"), "main", [])


def _account() -> ServerRequestInterface:
    return ServerRequest("GET", "https://testserver/account")


async def test_it_takes_a_post_to_the_check_path_and_nothing_else() -> None:
    authenticator = (await _Bench().prepare()).signed_in()

    assert authenticator.supports(ServerRequest("POST", _CHECK)) is True
    assert authenticator.supports(ServerRequest("GET", _CHECK)) is False
    assert authenticator.supports(ServerRequest("POST", "https://testserver/login")) is False


async def test_a_body_that_is_not_exactly_json_is_refused_before_any_options_are_taken() -> None:
    bench = await _Bench().prepare()

    with pytest.raises(BadCredentialsError):
        _ = await bench.signed_in().authenticate(bench.posted("text/plain"))

    assert bench.lookups == 0
    assert await bench.storage.take(bench.request(), CHALLENGE) is not None


async def test_a_body_that_is_no_credential_is_refused() -> None:
    bench = await _Bench().prepare()

    with pytest.raises(BadCredentialsError):
        _ = await bench.signed_in().authenticate(bench.request(b'{"id": 1}'))


@pytest.mark.parametrize(
    "scope",
    [None, "firewall:main:registration", "firewall:admin:login"],
    ids=["none", "registration", "another-firewall"],
)
async def test_an_assertion_answering_no_options_of_this_sign_in_is_refused_before_any_lookup(
    scope: str | None,
) -> None:
    bench = await _Bench(scope).prepare()

    with pytest.raises(BadCredentialsError):
        _ = await bench.signed_in().authenticate(bench.posted())

    assert bench.lookups == 0


async def test_an_assertion_passing_the_early_checks_is_a_passport_of_its_user() -> None:
    bench = await _Bench().prepare()

    passport = await bench.signed_in().authenticate(bench.posted())

    assert passport.get_user_badge().get_user_identifier() == "ada"
    credentials = passport.get_badge(WebauthnCredentials)
    assert credentials is not None
    assert not credentials.is_resolved()
    assert credentials.get_record().get_credential_id() == bench.credential.credential_id
    assert not passport.has_badge(RememberMeBadge)


async def test_a_firewall_letting_passkeys_be_remembered_asks_for_the_cookie() -> None:
    bench = await _Bench().prepare()

    passport = await bench.signed_in(remember_me=True).authenticate(bench.posted())

    assert passport.has_badge(RememberMeBadge)


async def test_an_unknown_id_in_a_usernameless_sign_in_is_named() -> None:
    bench = await _Bench().prepare()
    _, stranger = bench.authenticator.create(CHALLENGE, b"\x09" * 32)
    document = bench.authenticator.get(stranger, CHALLENGE)

    with pytest.raises(UnknownCredentialError):
        _ = await bench.signed_in().authenticate(bench.request(json.dumps(document).encode()))


async def test_the_token_is_the_ordinary_one_carrying_what_the_assertion_proved() -> None:
    bench = await _Bench().prepare()
    authenticator = bench.signed_in()
    passport = await authenticator.authenticate(bench.posted())
    passport.set_attribute(WebauthnTokenAttributes.USER_VERIFIED, value=True)
    passport.set_attribute("something_else", value=True)
    passport.get_user_badge().set_user_loader(InMemoryUser)

    token = await authenticator.create_token(passport, "main")

    assert type(token) is PostAuthenticationToken
    assert token.get_attributes().get(WebauthnTokenAttributes.USER_VERIFIED) is True
    assert "something_else" not in token.get_attributes()


async def test_an_unknown_id_is_answered_with_its_id_for_the_page_to_signal() -> None:
    authenticator = (await _Bench().prepare()).signed_in()

    response = await authenticator.on_authentication_failure(
        ServerRequest("POST", _CHECK), UnknownCredentialError("AQID")
    )

    assert response is not None
    assert response.get_status_code() == 401
    assert await _document(response) == {"error": "unknown_credential", "credential_id": "AQID"}
    assert response.get_header_line("Cache-Control") == "no-store"


async def test_every_other_refusal_is_answered_with_the_generic_message() -> None:
    authenticator = (await _Bench().prepare()).signed_in()

    response = await authenticator.on_authentication_failure(
        ServerRequest("POST", _CHECK), BadCredentialsError("The signature does not verify.")
    )

    assert response is not None
    assert response.get_status_code() == 401
    assert await _document(response) == {"error": "Invalid credentials."}


async def test_a_sign_in_is_answered_in_json_with_where_to_go() -> None:
    authenticator = (await _Bench().prepare()).signed_in()
    request = in_a_session(Session(MemorySessionStorage()))

    response = await authenticator.on_authentication_success(request, _token(), "main")

    assert response is not None
    assert response.get_status_code() == 200
    assert await _document(response) == {"status": "signed_in", "target_path": "/"}


_SPA = "https://app.example.com"


async def _signed_in_to(authenticator: WebauthnAuthenticator, session: Session) -> object:
    """Return the target the JSON answer names for a sign-in in ``session``."""
    response = await authenticator.on_authentication_success(
        in_a_session(session), _token(), "main"
    )
    document = await _document(response)
    assert isinstance(document, dict)
    return cast("dict[str, object]", document)["target_path"]


async def test_a_sign_in_no_page_was_kept_for_is_sent_to_the_configured_default() -> None:
    authenticator = (await _Bench().prepare()).signed_in(default_target_path=_SPA)

    assert await _signed_in_to(authenticator, Session(MemorySessionStorage())) == _SPA


async def test_a_kept_page_of_the_request_s_origin_outranks_the_default_and_is_followed_once() -> (
    None
):
    authenticator = (await _Bench().prepare()).signed_in(default_target_path=_SPA)
    session = Session(MemorySessionStorage())
    await save_target_path(session, "main", "https://testserver/authorize?client_id=spa")

    target = await _signed_in_to(authenticator, session)

    assert target == "https://testserver/authorize?client_id=spa"
    assert await get_target_path(session, "main") is None


async def test_a_kept_page_of_another_origin_is_dropped_for_the_default() -> None:
    authenticator = (await _Bench().prepare()).signed_in(default_target_path=_SPA)
    session = Session(MemorySessionStorage())
    await save_target_path(session, "main", "https://evil.example/phish")

    target = await _signed_in_to(authenticator, session)

    assert target == _SPA
    assert await get_target_path(session, "main") is None


async def test_always_using_the_default_outranks_a_kept_page() -> None:
    authenticator = (await _Bench().prepare()).signed_in(
        default_target_path=_SPA, always_use_default_target_path=True
    )
    session = Session(MemorySessionStorage())
    await save_target_path(session, "main", "/account")

    assert await _signed_in_to(authenticator, session) == _SPA


@final
class _KeptPageReader:
    """An application's own answer, reading the page kept for the return trip."""

    def __init__(self, session: Session) -> None:
        self.session = session
        self.kept: list[str | None] = []

    async def on_authentication_success(
        self, request: ServerRequestInterface, token: TokenInterface
    ) -> None:
        del request, token
        self.kept.append(await get_target_path(self.session, "main"))


async def test_a_configured_answer_finds_the_kept_page_still_there() -> None:
    session = Session(MemorySessionStorage())
    await save_target_path(session, "main", "/account")
    answer = _KeptPageReader(session)
    authenticator = (await _Bench().prepare()).signed_in(success_answer=answer)

    _ = await authenticator.on_authentication_success(in_a_session(session), _token(), "main")

    assert answer.kept == ["/account"]


async def test_with_a_login_page_an_unauthenticated_request_is_sent_there() -> None:
    authenticator = (await _Bench().prepare()).signed_in(login_path="/login")

    response = await authenticator.start(_account())

    assert response.get_status_code() == 302
    assert response.get_header_line("Location").endswith("/login")
    assert not isinstance(authenticator, FallbackAuthenticationEntryPointInterface)


async def test_without_one_it_is_answered_401_in_json_as_a_stand_in() -> None:
    authenticator = (await _Bench().prepare()).signed_in()

    response = await authenticator.start(_account())

    assert response.get_status_code() == 401
    assert await _document(response) == {"error": "authentication_required"}
    assert isinstance(authenticator, FallbackAuthenticationEntryPointInterface)


async def test_a_re_authentication_keeps_who_is_asked_for_the_login_page() -> None:
    authenticator = (await _Bench().prepare()).signed_in(login_path="/login")
    session = Session(MemorySessionStorage())
    request = in_a_session(session).with_attribute(
        SecurityRequestAttributes.RE_AUTHENTICATION_ATTRIBUTE, "IS_AUTHENTICATED_RECENTLY"
    )

    response = await authenticator.start_re_authentication(request, _token())

    assert response.get_status_code() == 302
    assert await session.get(SecurityRequestAttributes.LAST_USERNAME) == "ada"


async def test_a_passkey_sign_in_is_the_users_own_act() -> None:
    assert (await _Bench().prepare()).signed_in().is_interactive()
