"""The chain step that carries an authenticated user across requests."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING, cast, final

import pytest
from starlette.datastructures import MutableHeaders
from xtr_cache import ArrayAdapter
from xtr_event_dispatcher import EventDispatcher
from xtr_http_foundation import MemorySessionStorage, Session, SessionCookieConfig
from xtr_http_foundation.session.storage.cache_pool_session_storage import (
    CachePoolSessionStorage,
)
from xtr_http_kernel import RequestEvent, ResponseEvent
from xtr_security_core.authentication.token.storage.token_storage import TokenStorage
from xtr_security_core.authentication.token.switch_user_token import SwitchUserToken
from xtr_security_core.exception import (
    AuthenticationError,
    InvalidArgumentError,
    UnsupportedUserError,
    UserNotFoundError,
)
from xtr_security_core.user.in_memory_user import InMemoryUser
from xtr_security_core.user.in_memory_user_provider import InMemoryUserProvider

from tests.support.dispatchers import RecordingDispatcher
from tests.support.messages import make_message
from tests.support.recording_logger import RecordingLogger
from xtr_security_http._security_state import SecurityState, security_state_of
from xtr_security_http.authenticator.token.post_authentication_token import PostAuthenticationToken
from xtr_security_http.event.check_refreshed_user_event import CheckRefreshedUserEvent
from xtr_security_http.event.token_deauthenticated_event import TokenDeauthenticatedEvent
from xtr_security_http.firewall.context_listener import ContextListener
from xtr_security_http.security_request_attributes import SecurityRequestAttributes
from xtr_security_http.session.session_token_serializer import SessionTokenSerializer

if TYPE_CHECKING:
    from collections.abc import Callable

    from xtr_http_foundation import SessionStorageInterface
    from xtr_security_core.authentication.token.token_interface import TokenInterface
    from xtr_security_core.user.user_interface import UserInterface
    from xtr_security_core.user.user_provider_interface import UserProviderInterface

pytestmark = pytest.mark.anyio

#: The session key a firewall named ``main`` stores its context under.
_MAIN_KEY = "_security.main"


@final
class _PlainPasswordUser:
    """A password-carrying user that does not compare itself.

    The in-memory user implements the equatable contract, so it answers the
    refresh comparison itself and the field-by-field rules never run; this
    user leaves them to do the comparing. It keeps no state of its own in a
    session either, so a session keeps it as a snapshot.
    """

    def __init__(self, identifier: str, password: str | None = None) -> None:
        self._identifier = identifier
        self._password = password

    def get_user_identifier(self) -> str:
        return self._identifier

    def get_roles(self) -> tuple[str, ...]:
        return ()

    def get_password(self) -> str | None:
        return self._password


@final
class _FakeProvider:
    """A user provider answering what it was built with, refreshed or loaded."""

    def __init__(
        self,
        *,
        supports: bool = True,
        refreshed: UserInterface | None = None,
        error: Exception | None = None,
    ) -> None:
        self._supports = supports
        self._refreshed = refreshed
        self._error = error

    async def load_user_by_identifier(self, identifier: str) -> UserInterface:
        if self._error is not None:
            raise self._error
        return self._refreshed if self._refreshed is not None else InMemoryUser(identifier)

    async def refresh_user(self, user: UserInterface) -> UserInterface:
        del user  # the provider answers from what it was built with, not from the user
        if self._error is not None:
            raise self._error
        assert self._refreshed is not None
        return self._refreshed

    def supports_class(self, user_class: type) -> bool:
        del user_class
        return self._supports


def _listener(
    providers: tuple[UserProviderInterface, ...] = (),
    *,
    storage: TokenStorage | None = None,
    session_storage: SessionStorageInterface | None = None,
    context_key: str = "main",
    logger: RecordingLogger | None = None,
) -> ContextListener:
    return ContextListener(
        storage if storage is not None else TokenStorage(),
        providers,
        context_key,
        session_storage if session_storage is not None else MemorySessionStorage(),
        logger=logger,
    )


def _request_event(cookie_session_id: str | None = None) -> RequestEvent:
    """Return a request event, reattaching ``cookie_session_id`` when given."""
    request = make_message(path="/account")
    if cookie_session_id is not None:
        request = request.with_cookie_params({"xtr_session": cookie_session_id})
    return RequestEvent(request, {})


def _response_event(state: dict[str, object], status: int = 200) -> ResponseEvent:
    """Return a ``status`` response event over the same state bag the request half used."""
    return ResponseEvent(
        make_message(path="/account"),
        state,
        status,
        MutableHeaders(),
    )


async def _session_holding(
    session_storage: SessionStorageInterface,
    key: str,
    value: object,
) -> str:
    """Store ``value`` under ``key`` in a saved session, and return the session's ID."""
    session = Session(session_storage)
    await session.set(key, value)
    await session.save()
    return session.get_id()


def _kept(token: TokenInterface) -> dict[str, object]:
    """Return the envelope a session keeps ``token`` in."""
    return SessionTokenSerializer().encode(token)


def _token(user: UserInterface, roles: tuple[str, ...] = ()) -> PostAuthenticationToken:
    return PostAuthenticationToken(user, "main", roles)


async def test_supports_answers_the_lazy_join_on_every_request() -> None:
    listener = _listener()

    assert await listener.supports(make_message()) is None


def test_the_chain_position_is_the_default_priority() -> None:
    """Tied with the authentication step, ahead of the access step at -255."""
    assert ContextListener.get_priority() == 0


def test_an_empty_context_key_is_refused() -> None:
    with pytest.raises(InvalidArgumentError):
        _ = _listener(context_key="")


async def test_a_session_token_is_restored_refreshed_and_stored() -> None:
    """The provider's fresh copy of the user is what the storage ends up holding."""
    session_storage = MemorySessionStorage()
    user = InMemoryUser("ada", password="hashed", roles=("ROLE_USER",))  # noqa: S106 -- a test fixture password, not a secret
    session_id = await _session_holding(
        session_storage,
        _MAIN_KEY,
        _kept(_token(user, ("ROLE_USER",))),
    )
    storage = TokenStorage()
    refreshed = InMemoryUser("ada", password="hashed", roles=("ROLE_USER",))  # noqa: S106 -- a test fixture password, not a secret
    listener = _listener(
        (_FakeProvider(refreshed=refreshed),), storage=storage, session_storage=session_storage
    )

    await listener.authenticate(_request_event(session_id))

    stored = storage.get_token()
    assert isinstance(stored, PostAuthenticationToken)
    assert stored.get_user() is refreshed  # the provider's fresh copy, not the rebuilt one
    assert stored.get_firewall_name() == "main"
    assert stored.get_role_names() == ("ROLE_USER",)


async def test_the_request_marks_the_firewall_run_and_parks_the_session() -> None:
    session_storage = MemorySessionStorage()
    session_id = await _session_holding(
        session_storage, _MAIN_KEY, _kept(_token(InMemoryUser("ada")))
    )
    listener = _listener(
        (_FakeProvider(refreshed=InMemoryUser("ada")),),
        session_storage=session_storage,
    )
    event = _request_event(session_id)

    await listener.authenticate(event)

    state: SecurityState = security_state_of(event.state)
    assert state.attributes[SecurityRequestAttributes.FIREWALL_RUN] == _MAIN_KEY
    parked = state.attributes[SecurityRequestAttributes.SESSION]
    assert isinstance(parked, Session)


async def test_the_session_is_reattached_by_the_cookie_the_firewall_configured() -> None:
    session_storage = MemorySessionStorage()
    session_id = await _session_holding(
        session_storage, _MAIN_KEY, _kept(_token(InMemoryUser("ada")))
    )
    storage = TokenStorage()
    listener = ContextListener(
        storage,
        (_FakeProvider(refreshed=InMemoryUser("ada")),),
        "main",
        session_storage,
        cookie=SessionCookieConfig(name="sid"),
    )
    request = make_message(path="/account").with_cookie_params({"sid": session_id})

    await listener.authenticate(RequestEvent(request, {}))

    stored = storage.get_token()
    assert stored is not None
    assert stored.get_user_identifier() == "ada"


async def test_the_parked_session_stages_the_cookie_the_firewall_configured() -> None:
    listener = ContextListener(
        TokenStorage(),
        (),
        "main",
        MemorySessionStorage(),
        cookie=SessionCookieConfig(name="sid", secure=True, domain="app.test"),
    )
    event = _request_event()

    await listener.authenticate(event)

    parked = security_state_of(event.state).attributes[SecurityRequestAttributes.SESSION]
    assert isinstance(parked, Session)
    assert parked.staged_set_cookie() == (
        f"sid={parked.get_id()}; path=/; domain=app.test; secure; httponly; samesite=lax"
    )


async def test_a_listener_given_no_cookie_stages_the_sessions_default() -> None:
    event = _request_event()

    await _listener().authenticate(event)

    parked = security_state_of(event.state).attributes[SecurityRequestAttributes.SESSION]
    assert isinstance(parked, Session)
    staged = parked.staged_set_cookie()
    # The session's own default, settled by the same request: Secure, the request being https.
    default = Session.from_request(event.request, MemorySessionStorage())
    expected = default.staged_set_cookie()
    assert staged is not None
    assert expected is not None
    assert staged.replace(parked.get_id(), "") == expected.replace(default.get_id(), "")


async def test_a_session_without_a_token_leaves_the_storage_empty() -> None:
    session_storage = MemorySessionStorage()
    session_id = await _session_holding(session_storage, "unrelated", "value")
    storage = TokenStorage()
    listener = _listener(
        (_FakeProvider(refreshed=InMemoryUser("ada")),),
        storage=storage,
        session_storage=session_storage,
    )

    await listener.authenticate(_request_event(session_id))

    assert storage.get_token() is None


async def test_a_corrupt_payload_leaves_the_storage_empty_without_failing_the_request() -> None:
    session_storage = MemorySessionStorage()
    session_id = await _session_holding(session_storage, _MAIN_KEY, "not a token at all")
    storage = TokenStorage()
    listener = _listener(
        (_FakeProvider(refreshed=InMemoryUser("ada")),),
        storage=storage,
        session_storage=session_storage,
    )

    await listener.authenticate(_request_event(session_id))

    assert storage.get_token() is None


async def test_a_foreign_object_payload_leaves_the_storage_empty() -> None:
    session_storage = MemorySessionStorage()
    session_id = await _session_holding(session_storage, _MAIN_KEY, {"identifier": "ada"})
    storage = TokenStorage()
    listener = _listener(
        (_FakeProvider(refreshed=InMemoryUser("ada")),),
        storage=storage,
        session_storage=session_storage,
    )

    await listener.authenticate(_request_event(session_id))

    assert storage.get_token() is None


async def test_a_value_that_is_no_envelope_goes_on_anonymous_with_a_warning() -> None:
    """A value the serializer cannot read back as a token is no envelope."""
    session_storage = MemorySessionStorage()
    session_id = await _session_holding(session_storage, _MAIN_KEY, "not-an-envelope")
    storage = TokenStorage()
    logger = RecordingLogger()
    provider = _FakeProvider(refreshed=InMemoryUser("ada"))
    listener = _listener(
        (provider,), storage=storage, session_storage=session_storage, logger=logger
    )

    await listener.authenticate(_request_event(session_id))

    assert storage.get_token() is None
    assert logger.messages("warning") == [
        "Expected a security token from the session, got something else.",
    ]
    assert logger.contexts("warning") == [
        {"key": _MAIN_KEY, "received": "str"},
    ]


async def test_an_envelope_of_another_version_goes_on_anonymous() -> None:
    session_storage = MemorySessionStorage()
    envelope = {**_kept(_token(InMemoryUser("ada"))), "v": 2}
    session_id = await _session_holding(session_storage, _MAIN_KEY, envelope)
    storage = TokenStorage()
    listener = _listener(
        (_FakeProvider(refreshed=InMemoryUser("ada")),),
        storage=storage,
        session_storage=session_storage,
    )

    await listener.authenticate(_request_event(session_id))

    assert storage.get_token() is None


async def test_an_envelope_keeping_no_user_is_refused() -> None:
    session_storage = MemorySessionStorage()
    envelope = {**_kept(_token(InMemoryUser("ada"))), "user": None}
    session_id = await _session_holding(session_storage, _MAIN_KEY, envelope)

    with pytest.raises(InvalidArgumentError, match="stores no user"):
        await _listener(session_storage=session_storage).authenticate(_request_event(session_id))


async def test_a_provider_not_supporting_the_class_is_skipped() -> None:
    """The refresh runs through the providers in order, past the ones that pass."""
    session_storage = MemorySessionStorage()
    user = InMemoryUser("ada")
    session_id = await _session_holding(session_storage, _MAIN_KEY, _kept(_token(user)))
    storage = TokenStorage()
    refusing = _FakeProvider(supports=False, refreshed=InMemoryUser("refused"))
    answering = _FakeProvider(refreshed=InMemoryUser("ada"))
    listener = _listener((refusing, answering), storage=storage, session_storage=session_storage)

    await listener.authenticate(_request_event(session_id))

    stored = storage.get_token()
    assert stored is not None
    assert stored.get_user_identifier() == "ada"


async def test_a_provider_refusing_the_user_hands_it_to_the_next() -> None:
    session_storage = MemorySessionStorage()
    session_id = await _session_holding(
        session_storage,
        _MAIN_KEY,
        _kept(_token(InMemoryUser("ada"))),
    )
    storage = TokenStorage()
    refusing = _FakeProvider(error=UnsupportedUserError("Not mine."))
    answering = _FakeProvider(refreshed=InMemoryUser("ada"))
    listener = _listener((refusing, answering), storage=storage, session_storage=session_storage)

    await listener.authenticate(_request_event(session_id))

    assert storage.get_token() is not None


async def test_a_changed_user_deauthenticates_and_announces_the_event() -> None:
    session_storage = MemorySessionStorage()
    user = InMemoryUser("ada", password="hashed")  # noqa: S106 -- a test fixture password, not a secret
    session_id = await _session_holding(session_storage, _MAIN_KEY, _kept(_token(user)))
    storage = TokenStorage()
    provider = _FakeProvider(refreshed=InMemoryUser("ada", password="rehashed"))  # noqa: S106 -- a test fixture password, not a secret
    dispatcher = EventDispatcher()
    announced: list[TokenDeauthenticatedEvent] = []
    dispatcher.add_listener(
        TokenDeauthenticatedEvent,
        _record_deauthentication(announced),
    )
    listener = ContextListener(
        storage,
        (provider,),
        "main",
        session_storage,
        dispatcher=dispatcher,
    )

    await listener.authenticate(_request_event(session_id))

    assert storage.get_token() is None
    assert len(announced) == 1
    event = announced[0]
    original = event.get_original_token()
    assert isinstance(original, PostAuthenticationToken)  # the token the session held
    assert original.get_user_identifier() == "ada"
    assert event.get_reason() == "the user has changed"
    assert event.get_provider_classes() == (_FakeProvider,)
    assert event.get_exception() is None


def _record_deauthentication(
    announced: list[TokenDeauthenticatedEvent],
) -> Callable[[TokenDeauthenticatedEvent], object]:
    """Return a listener appending every deauthentication event to ``announced``."""

    async def record(event: TokenDeauthenticatedEvent) -> None:
        announced.append(event)

    return record


async def test_a_user_no_provider_finds_deauthenticates_with_its_own_reason() -> None:
    session_storage = MemorySessionStorage()
    session_id = await _session_holding(
        session_storage,
        _MAIN_KEY,
        _kept(_token(InMemoryUser("ada"))),
    )
    storage = TokenStorage()
    provider = _FakeProvider(error=UserNotFoundError("ada"))
    dispatcher = EventDispatcher()
    announced: list[TokenDeauthenticatedEvent] = []
    dispatcher.add_listener(TokenDeauthenticatedEvent, _record_deauthentication(announced))
    listener = ContextListener(
        storage,
        (provider,),
        "main",
        session_storage,
        dispatcher=dispatcher,
    )

    await listener.authenticate(_request_event(session_id))

    assert storage.get_token() is None
    assert len(announced) == 1
    assert announced[0].get_reason() == "the user could not be found by any user provider"
    assert announced[0].get_provider_classes() == (_FakeProvider,)


async def test_a_user_kept_whole_that_no_provider_supports_is_refused() -> None:
    session_storage = MemorySessionStorage()
    session_id = await _session_holding(
        session_storage,
        _MAIN_KEY,
        _kept(_token(InMemoryUser("ada"))),
    )
    listener = _listener((_FakeProvider(supports=False),), session_storage=session_storage)

    with pytest.raises(UnsupportedUserError):
        await listener.authenticate(_request_event(session_id))


async def test_a_listener_may_deauthenticate_with_its_own_reason() -> None:
    """The refreshed-user check lets a listener add a reason the built-in comparison missed."""
    session_storage = MemorySessionStorage()
    user = InMemoryUser("ada", password="hashed")  # noqa: S106 -- a test fixture password, not a secret
    session_id = await _session_holding(session_storage, _MAIN_KEY, _kept(_token(user)))
    storage = TokenStorage()
    provider = _FakeProvider(refreshed=InMemoryUser("ada", password="hashed"))  # noqa: S106 -- a test fixture password, not a secret
    dispatcher = EventDispatcher()
    reason = AuthenticationError("The account was disabled.")

    async def disable(event: CheckRefreshedUserEvent) -> None:
        event.set_user_changed(True, reason)  # noqa: FBT003 -- the event's own signature takes the verdict positionally

    dispatcher.add_listener(CheckRefreshedUserEvent, disable)
    announced: list[TokenDeauthenticatedEvent] = []
    dispatcher.add_listener(TokenDeauthenticatedEvent, _record_deauthentication(announced))
    listener = ContextListener(
        storage,
        (provider,),
        "main",
        session_storage,
        dispatcher=dispatcher,
    )

    await listener.authenticate(_request_event(session_id))

    assert storage.get_token() is None
    assert len(announced) == 1
    assert announced[0].get_reason() == str(reason)
    assert announced[0].get_exception() is reason


async def test_a_listener_may_clear_the_builtin_verdict() -> None:
    session_storage = MemorySessionStorage()
    user = InMemoryUser("ada", password="hashed")  # noqa: S106 -- a test fixture password, not a secret
    session_id = await _session_holding(session_storage, _MAIN_KEY, _kept(_token(user)))
    storage = TokenStorage()
    provider = _FakeProvider(refreshed=InMemoryUser("ada", password="rehashed"))  # noqa: S106 -- a test fixture password, not a secret
    dispatcher = EventDispatcher()

    async def keep(event: CheckRefreshedUserEvent) -> None:
        event.set_user_changed(False)

    dispatcher.add_listener(CheckRefreshedUserEvent, keep)
    listener = ContextListener(
        storage,
        (provider,),
        "main",
        session_storage,
        dispatcher=dispatcher,
    )

    await listener.authenticate(_request_event(session_id))

    assert storage.get_token() is not None


async def test_a_snapshot_whose_password_did_not_change_does_not_log_out() -> None:
    """The snapshot keeps the password's digest, and the same password reloads as equal."""
    session_storage = MemorySessionStorage()
    user = _PlainPasswordUser("ada", "hashed")
    session_id = await _session_holding(session_storage, _MAIN_KEY, _kept(_token(user)))
    storage = TokenStorage()
    provider = _FakeProvider(refreshed=_PlainPasswordUser("ada", "hashed"))
    listener = _listener((provider,), storage=storage, session_storage=session_storage)

    await listener.authenticate(_request_event(session_id))

    assert storage.get_token() is not None


async def test_a_snapshot_whose_password_changed_logs_out() -> None:
    session_storage = MemorySessionStorage()
    user = _PlainPasswordUser("ada", "hashed")
    session_id = await _session_holding(session_storage, _MAIN_KEY, _kept(_token(user)))
    storage = TokenStorage()
    provider = _FakeProvider(refreshed=_PlainPasswordUser("ada", "rehashed"))
    listener = _listener((provider,), storage=storage, session_storage=session_storage)

    await listener.authenticate(_request_event(session_id))

    assert storage.get_token() is None


async def test_an_account_disabled_since_the_login_is_logged_out_on_the_next_request() -> None:
    """The ``enabled`` flag the in-memory user compares survives the session."""
    users = InMemoryUserProvider({"ada": {"password": "hashed", "roles": ["ROLE_USER"]}})
    session_storage = MemorySessionStorage()
    login = _token(await users.load_user_by_identifier("ada"), ("ROLE_USER",))
    session_id = await _session_holding(session_storage, _MAIN_KEY, _kept(login))
    users.add_user(InMemoryUser("ada", password="hashed", roles=("ROLE_USER",), enabled=False))  # noqa: S106 -- a test fixture password, not a secret
    storage = TokenStorage()
    listener = _listener((users,), storage=storage, session_storage=session_storage)

    await listener.authenticate(_request_event(session_id))

    assert storage.get_token() is None


async def test_an_account_unchanged_since_the_login_stays_signed_in() -> None:
    users = InMemoryUserProvider({"ada": {"password": "hashed", "roles": ["ROLE_USER"]}})
    session_storage = MemorySessionStorage()
    login = _token(await users.load_user_by_identifier("ada"), ("ROLE_USER",))
    session_id = await _session_holding(session_storage, _MAIN_KEY, _kept(login))
    storage = TokenStorage()
    listener = _listener((users,), storage=storage, session_storage=session_storage)

    await listener.authenticate(_request_event(session_id))

    stored = storage.get_token()
    assert stored is not None
    assert stored.get_user() == await users.load_user_by_identifier("ada")


async def test_the_response_half_stores_the_authenticated_token_as_its_envelope() -> None:
    session_storage = MemorySessionStorage()
    session_id = await _session_holding(session_storage, "unrelated", None)
    storage = TokenStorage()
    listener = _listener(session_storage=session_storage, storage=storage)
    state: dict[str, object] = {}
    request_event = _request_event(session_id)
    await listener.authenticate(request_event)
    # The request half parks the session and the mark on the same bag the
    # response event carries.
    state.update(request_event.state)
    token = _token(InMemoryUser("ada", password="hashed"), ("ROLE_USER",))  # noqa: S106 -- a test fixture password, not a secret
    storage.set_token(token)

    await listener.on_response(_response_event(state))

    parked = security_state_of(state).attributes[SecurityRequestAttributes.SESSION]
    assert isinstance(parked, Session)
    kept = await parked.get(_MAIN_KEY)
    assert isinstance(kept, dict)
    assert kept == _kept(token)
    assert json.loads(json.dumps(kept)) == kept
    assert "hashed" not in json.dumps(kept)


async def test_the_response_half_refuses_a_token_a_session_cannot_keep() -> None:
    """A token whose attribute does not come back from JSON fails the response loudly."""
    session_storage = MemorySessionStorage()
    storage = TokenStorage()
    listener = _listener(session_storage=session_storage, storage=storage)
    request_event = _request_event()
    await listener.authenticate(request_event)
    state: dict[str, object] = dict(request_event.state)
    token = _token(InMemoryUser("ada"))
    token.set_attribute("scopes", ("read", "write"))
    storage.set_token(token)

    with pytest.raises(InvalidArgumentError, match='"scopes"'):
        await listener.on_response(_response_event(state))


@pytest.mark.parametrize(
    "storage_of",
    [MemorySessionStorage, lambda: CachePoolSessionStorage(ArrayAdapter())],
    ids=["memory", "cache_pool"],
)
async def test_a_token_written_back_is_restored_on_the_next_request(
    storage_of: Callable[[], SessionStorageInterface],
) -> None:
    """Both storages hand the next request the same token: the envelope is JSON either way."""
    users = InMemoryUserProvider({"ada": {"password": "hashed", "roles": ["ROLE_USER"]}})
    storage = TokenStorage()
    listener = _listener((users,), storage=storage, session_storage=storage_of())
    first = _request_event()
    await listener.authenticate(first)
    state: dict[str, object] = dict(first.state)
    login = _token(await users.load_user_by_identifier("ada"), ("ROLE_USER",))
    login.set_authentication_proofs({"pwd": 1_700_000_000})
    storage.set_token(login)
    await listener.on_response(_response_event(state))
    parked = security_state_of(state).attributes[SecurityRequestAttributes.SESSION]
    assert isinstance(parked, Session)
    await parked.save()
    storage.set_token(None)

    await listener.authenticate(_request_event(parked.get_id()))

    restored = storage.get_token()
    assert isinstance(restored, PostAuthenticationToken)
    assert restored.get_user() == await users.load_user_by_identifier("ada")
    assert restored.get_role_names() == ("ROLE_USER",)
    assert dict(restored.get_authentication_proofs()) == {"pwd": 1_700_000_000}


async def test_the_response_half_removes_the_key_of_an_anonymous_request() -> None:
    session_storage = MemorySessionStorage()
    session_id = await _session_holding(
        session_storage, _MAIN_KEY, _kept(_token(InMemoryUser("ada")))
    )
    storage = TokenStorage()
    provider = _FakeProvider(refreshed=InMemoryUser("ada"))
    listener = _listener((provider,), session_storage=session_storage, storage=storage)
    request_event = _request_event(session_id)
    await listener.authenticate(request_event)
    state: dict[str, object] = {}
    state.update(request_event.state)
    # The request stored the token; a logout empties the storage before the
    # response, which is what the removal answers.
    assert storage.get_token() is not None
    storage.set_token(None)

    await listener.on_response(_response_event(state))

    parked = security_state_of(state).attributes[SecurityRequestAttributes.SESSION]
    assert isinstance(parked, Session)
    assert await parked.get(_MAIN_KEY) is None


async def test_a_server_error_still_removes_the_key_of_a_request_that_ended_anonymous() -> None:
    """A logout or a deauthentication a failure followed is kept all the same.

    Left as it was, the session would hand the next request the token this
    one dropped, and the browser would still be signed in.
    """
    session_storage = MemorySessionStorage()
    session_id = await _session_holding(
        session_storage, _MAIN_KEY, _kept(_token(InMemoryUser("ada")))
    )
    storage = TokenStorage()
    provider = _FakeProvider(refreshed=InMemoryUser("ada"))
    listener = _listener((provider,), session_storage=session_storage, storage=storage)
    request_event = _request_event(session_id)
    await listener.authenticate(request_event)
    state: dict[str, object] = dict(request_event.state)
    storage.set_token(None)

    await listener.on_response(_response_event(state, 500))

    parked = security_state_of(state).attributes[SecurityRequestAttributes.SESSION]
    assert isinstance(parked, Session)
    assert await parked.get(_MAIN_KEY) is None


async def test_the_response_half_skips_a_request_the_listener_never_ran() -> None:
    """No firewall-run mark: the response is not this listener's to store."""
    session_storage = MemorySessionStorage()
    session_id = await _session_holding(session_storage, _MAIN_KEY, "sentinel")
    storage = TokenStorage()
    storage.set_token(_token(InMemoryUser("ada")))
    listener = _listener(session_storage=session_storage, storage=storage)
    state: dict[str, object] = {}
    # A request another firewall ran: a session and a token, but no mark of
    # this listener's own key.
    session = Session(session_storage, cookie_value=session_id)
    await session.start()
    security_state_of(state).attributes[SecurityRequestAttributes.SESSION] = session

    await listener.on_response(_response_event(state))

    assert await session.get(_MAIN_KEY) == "sentinel"


async def test_the_response_half_skips_a_mark_of_another_firewall() -> None:
    session_storage = MemorySessionStorage()
    session_id = await _session_holding(session_storage, _MAIN_KEY, "sentinel")
    storage = TokenStorage()
    storage.set_token(_token(InMemoryUser("ada")))
    listener = _listener(session_storage=session_storage, storage=storage)
    state: dict[str, object] = {}
    session = Session(session_storage, cookie_value=session_id)
    await session.start()
    marked = security_state_of(state).attributes
    marked[SecurityRequestAttributes.FIREWALL_RUN] = "_security.other"
    marked[SecurityRequestAttributes.SESSION] = session

    await listener.on_response(_response_event(state))

    assert await session.get(_MAIN_KEY) == "sentinel"


async def test_the_response_half_skips_a_request_without_a_session() -> None:
    """No session parked: nothing to store into, and no failure."""
    storage = TokenStorage()
    storage.set_token(_token(InMemoryUser("ada")))
    listener = _listener(storage=storage)
    state: dict[str, object] = {}
    security_state_of(state).attributes[SecurityRequestAttributes.FIREWALL_RUN] = _MAIN_KEY

    await listener.on_response(_response_event(state))


@final
class _PerUserProvider:
    """Reloads each user as a fresh copy of the one it was asked for."""

    __slots__ = ("refreshed_users",)

    def __init__(self) -> None:
        self.refreshed_users: dict[str, InMemoryUser] = {}

    async def refresh_user(self, user: UserInterface) -> InMemoryUser:
        """Answer a fresh user of the same identifier, recording the reload."""
        refreshed = InMemoryUser(user.get_user_identifier())
        self.refreshed_users[user.get_user_identifier()] = refreshed
        return refreshed

    async def load_user_by_identifier(self, identifier: str) -> InMemoryUser:
        """Load the user named by ``identifier``."""
        return InMemoryUser(identifier)

    def supports_class(self, user_class: type) -> bool:
        """Tell whether ``user_class`` is the in-memory user."""
        return issubclass(user_class, InMemoryUser)


@final
class _ChangedPasswordProvider:
    """Reloads one user changed, and every other as a fresh copy of itself."""

    __slots__ = ("_changed_identifier",)

    def __init__(self, changed_identifier: str) -> None:
        self._changed_identifier = changed_identifier

    async def refresh_user(self, user: UserInterface) -> InMemoryUser:
        """Answer the changed user for the one identifier, a fresh copy for the rest."""
        if user.get_user_identifier() == self._changed_identifier:
            return InMemoryUser(
                user.get_user_identifier(),
                password="rehashed",  # noqa: S106 -- a test password, not a credential
            )
        return InMemoryUser(user.get_user_identifier())

    async def load_user_by_identifier(self, identifier: str) -> InMemoryUser:
        """Load the user named by ``identifier``."""
        return InMemoryUser(identifier)

    def supports_class(self, user_class: type) -> bool:
        """Tell whether ``user_class`` is the in-memory user."""
        return issubclass(user_class, InMemoryUser)


async def test_a_switch_token_refreshes_the_original_user_first() -> None:
    """The impersonator's token is reloaded before the switched one, both holding fresh users."""
    provider = _PerUserProvider()
    original = _token(InMemoryUser("admin"))
    switched = SwitchUserToken(InMemoryUser("ada"), "main", ("ROLE_USER",), original, "/admin")
    session_storage = MemorySessionStorage()
    session_id = await _session_holding(session_storage, _MAIN_KEY, _kept(switched))
    storage = TokenStorage()
    listener = _listener((provider,), session_storage=session_storage, storage=storage)

    await listener.authenticate(_request_event(session_id))

    stored = storage.get_token()
    assert isinstance(stored, SwitchUserToken)
    assert stored.get_original_token().get_user() is provider.refreshed_users["admin"]
    assert stored.get_user() is provider.refreshed_users["ada"]
    assert stored.get_originated_from_uri() == "/admin"


async def test_a_deauthenticated_original_deauthenticates_the_switch_with_its_result() -> None:
    """A reload that ends the impersonator's session ends the switch with the same reason."""
    provider = _ChangedPasswordProvider("admin")
    original = _token(InMemoryUser("admin"))
    switched = SwitchUserToken(InMemoryUser("ada"), "main", ("ROLE_USER",), original)
    session_storage = MemorySessionStorage()
    session_id = await _session_holding(session_storage, _MAIN_KEY, _kept(switched))
    storage = TokenStorage()
    dispatcher = RecordingDispatcher()
    listener = ContextListener(
        storage,
        (provider,),
        "main",
        session_storage,
        dispatcher=dispatcher,
    )

    await listener.authenticate(_request_event(session_id))

    assert storage.get_token() is None
    deauthenticated = [
        event for event in dispatcher.events if isinstance(event, TokenDeauthenticatedEvent)
    ]
    (event,) = deauthenticated
    restored = event.get_original_token()
    assert isinstance(restored, SwitchUserToken)  # the switch the session held
    assert restored.get_user_identifier() == "ada"
    assert event.get_reason() == "the user has changed"


async def test_a_switch_token_whose_original_carries_no_user_refreshes_only_its_own() -> None:
    """A switch standing on a token about nobody skips the recursion and reloads its own user."""
    provider = _PerUserProvider()
    envelope = _kept(
        SwitchUserToken(InMemoryUser("ada"), "main", ("ROLE_USER",), _token(InMemoryUser("admin")))
    )
    state = cast("dict[str, object]", envelope["state"])
    cast("dict[str, object]", state["original"])["user"] = None
    session_storage = MemorySessionStorage()
    session_id = await _session_holding(session_storage, _MAIN_KEY, envelope)
    storage = TokenStorage()
    listener = _listener((provider,), session_storage=session_storage, storage=storage)

    await listener.authenticate(_request_event(session_id))

    stored = storage.get_token()
    assert isinstance(stored, SwitchUserToken)
    assert list(provider.refreshed_users) == ["ada"]
