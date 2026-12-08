"""The prompt step, built by hand, decides a sign-in's ``prompt`` and ``max_age``.

The authorization server is a real one over in-memory storage, so the request
the step reads is validated as the authorization endpoint validates it. No
firewall runs: the token the chain would have restored is put in the storage
directly, and a session is parked by hand where a test needs one, as on a
stateful firewall; elsewhere none is, as on a firewall that keeps none.

Where the end-user stands is read through a resolver that knows a sign-in still
in progress, as a second step's package teaches the application's: signed in,
signing in, or nobody, each against every ``prompt`` and ``max_age``.
"""

from __future__ import annotations

from datetime import timedelta
from typing import TYPE_CHECKING, Final
from urllib.parse import parse_qsl, urlencode, urlsplit

import pytest
from xtr_event_dispatcher import EventDispatcher
from xtr_http_foundation import MemorySessionStorage, Session
from xtr_http_kernel import RequestEvent
from xtr_http_kernel.bridge import ResponseFactory, StarletteHttpFactory
from xtr_http_message import ServerRequest
from xtr_security_core.authentication.token.remember_me_token import RememberMeToken
from xtr_security_core.authentication.token.storage.token_storage import TokenStorage
from xtr_security_core.user.in_memory_user import InMemoryUser
from xtr_security_http._security_state import security_state_of
from xtr_security_http.authenticator.token.post_authentication_token import (
    PostAuthenticationToken,
)
from xtr_security_http.http_utils import HttpUtils
from xtr_security_http.security_request_attributes import SecurityRequestAttributes
from xtr_security_http.util.target_path import get_target_path
from xtr_security_oauth2_server.entity import Client
from xtr_security_oauth2_server_core.authorization_server import AuthorizationServer

from tests.support.encryption import ENCRYPTION_KEY
from tests.support.repositories import (
    InMemoryAccessTokenRepository,
    InMemoryAuthCodeRepository,
    InMemoryClientRepository,
    InMemoryRefreshTokenRepository,
    InMemoryScopeRepository,
)
from tests.support.sign_in_in_progress import SecondStepTrustResolver, SignInInProgressToken
from tests.support.signing import FROZEN_NOW, ISSUER, make_clock, make_signer
from xtr_security_openid_connect_server.exception.invalid_configuration_error import (
    InvalidConfigurationError,
)
from xtr_security_openid_connect_server.firewall._demanded_sign_in import kept_demand
from xtr_security_openid_connect_server.firewall.open_id_prompt_listener import (
    OpenIdPromptListener,
)
from xtr_security_openid_connect_server.grant.open_id_auth_code_grant import OpenIdAuthCodeGrant
from xtr_security_openid_connect_server.prompt import (
    RE_AUTHENTICATION_MAX_AGE,
    RE_AUTHENTICATION_PROMPT_LOGIN,
)
from xtr_security_openid_connect_server.re_authentication_demand import ReAuthenticationDemand

if TYPE_CHECKING:
    from xtr_clock import MockClock
    from xtr_http_message_contracts import ServerRequestInterface
    from xtr_security_core.authentication.token.token_interface import TokenInterface

pytestmark = pytest.mark.anyio

_REDIRECT_URI = "https://client.test/callback"
_NOW = int(FROZEN_NOW.timestamp())
_ALICE: Final = InMemoryUser("alice", roles=["ROLE_USER"])
_FIREWALL: Final = "main"
_LOGIN_PATH: Final = "/login"


def _server(clock: MockClock) -> AuthorizationServer:
    clients = InMemoryClientRepository()
    client = Client()
    client.set_identifier("my-client")
    client.set_name("my-client")
    client.set_redirect_uri([_REDIRECT_URI])
    client.set_confidential(True)
    clients.add(client, "s3cret")
    server = AuthorizationServer(
        clients,
        InMemoryAccessTokenRepository(),
        InMemoryScopeRepository("openid"),
        make_signer("RS256", clock=clock),
        ENCRYPTION_KEY,
        "key",
        EventDispatcher(),
        None,
    )
    server.enable_grant_type(
        OpenIdAuthCodeGrant(
            EventDispatcher(),
            clock,
            InMemoryAuthCodeRepository(),
            InMemoryRefreshTokenRepository(),
            timedelta(minutes=10),
            timedelta(days=7),
            False,
        ),
    )
    return server


def _signed_in(*proofs: int) -> TokenInterface:
    token = PostAuthenticationToken(_ALICE, _FIREWALL, ["ROLE_USER"])
    token.set_authentication_proofs({f"method-{index}": at for index, at in enumerate(proofs)})
    return token


def _in_progress(password_proven_at: int = _NOW) -> TokenInterface:
    """Return a sign-in whose password is proven and whose second step is still to come."""
    token = SignInInProgressToken(_ALICE, _FIREWALL, ["ROLE_USER"])
    token.set_authentication_proofs({"pwd": password_proven_at})
    return token


def _remembered() -> TokenInterface:
    return RememberMeToken(_ALICE, _FIREWALL)


def _holding(token: TokenInterface | None) -> TokenStorage:
    storage = TokenStorage()
    storage.set_token(token)
    return storage


def _listener(token: TokenInterface | None = None) -> OpenIdPromptListener:
    return _listener_over(_holding(token))


def _listener_over(
    storage: TokenStorage,
    demand: ReAuthenticationDemand | None = None,
) -> OpenIdPromptListener:
    clock = make_clock()
    return OpenIdPromptListener(
        storage,
        _server(clock),
        HttpUtils(ResponseFactory()),
        ResponseFactory(),
        StarletteHttpFactory(),
        trust_resolver=SecondStepTrustResolver(clock=clock),
        re_authentication_demand=demand if demand is not None else ReAuthenticationDemand(),
        login_path=_LOGIN_PATH,
        login_firewall=_FIREWALL,
        authorize_path="/authorize",
        clock=clock,
    )


def _authorize(path: str = "/authorize", **extra: str) -> ServerRequestInterface:
    query = {
        "response_type": "code",
        "client_id": "my-client",
        "redirect_uri": _REDIRECT_URI,
        "scope": "openid",
        "state": "xyz",
        **extra,
    }
    return ServerRequest("GET", f"{path}?{urlencode(query)}").with_query_params(query)


async def _decided(listener: OpenIdPromptListener, **extra: str) -> RequestEvent:
    event = RequestEvent(_authorize(**extra), {})
    await listener.authenticate(event)
    return event


async def _decided_in_a_session(
    listener: OpenIdPromptListener,
    **extra: str,
) -> tuple[RequestEvent, Session]:
    """Decide the request with a session parked on it, as a stateful firewall's chain parks one."""
    event = RequestEvent(_authorize(**extra), {})
    session = Session(MemorySessionStorage())
    security_state_of(event.state).attributes[SecurityRequestAttributes.SESSION] = session
    await listener.authenticate(event)
    return event, session


def _location_query(event: RequestEvent) -> dict[str, str]:
    assert event.response is not None
    assert event.response.status_code == 302
    return dict(parse_qsl(urlsplit(event.response.headers["location"]).query))


def _sent_to_sign_in(event: RequestEvent) -> bool:
    return (
        event.response is not None
        and event.response.status_code == 302
        and event.response.headers["location"] == _LOGIN_PATH
    )


async def _kept_to_return_to(session: Session) -> dict[str, str]:
    """Return the query of the request kept in ``session`` for the way back."""
    target = await get_target_path(session, _FIREWALL)
    assert target is not None
    return dict(parse_qsl(urlsplit(target).query))


async def _re_authentication_asked_for(session: Session) -> object:
    return await session.get(SecurityRequestAttributes.RE_AUTHENTICATION_ATTRIBUTE)


def _requested(target: str) -> ServerRequestInterface:
    """Return the request a browser makes for ``target``, a path and its query."""
    return ServerRequest("GET", target).with_query_params(dict(parse_qsl(urlsplit(target).query)))


async def _posted_back(session: Session) -> ServerRequestInterface:
    """Return the request kept in ``session``, posted back by a consent form with its answer."""
    target = await get_target_path(session, _FIREWALL)
    assert target is not None
    return (
        ServerRequest("POST", target, {"Content-Type": "application/x-www-form-urlencoded"})
        .with_query_params(dict(parse_qsl(urlsplit(target).query)))
        .with_parsed_body({"consent": "yes"})
    )


async def _returned(
    storage: TokenStorage,
    session: Session,
    request: ServerRequestInterface | None = None,
) -> tuple[RequestEvent, ReAuthenticationDemand]:
    """Decide the request kept in ``session`` — or ``request`` — with that session parked again.

    A request of its own: a step and a demand of their own, over the same
    token storage and session.
    """
    if request is None:
        target = await get_target_path(session, _FIREWALL)
        assert target is not None
        request = _requested(target)
    event = RequestEvent(request, {})
    security_state_of(event.state).attributes[SecurityRequestAttributes.SESSION] = session
    demand = ReAuthenticationDemand()
    await _listener_over(storage, demand).authenticate(event)
    return event, demand


async def test_it_runs_on_the_authorization_endpoint() -> None:
    assert await _listener().supports(_authorize()) is True


async def test_it_leaves_every_other_path_alone() -> None:
    assert await _listener().supports(_authorize("/token")) is False


def test_it_runs_after_the_token_is_known_and_before_access_control() -> None:
    assert OpenIdPromptListener.get_priority() == -200


async def test_a_request_asking_nothing_of_the_sign_in_is_left_to_the_endpoint() -> None:
    event = await _decided(_listener())

    assert event.response is None


async def test_a_sign_in_in_progress_asked_nothing_of_is_left_to_the_endpoint() -> None:
    storage = _holding(_in_progress())

    event = await _decided(_listener_over(storage))

    assert event.response is None
    assert isinstance(storage.get_token(), SignInInProgressToken)


# A request asking that nothing be shown


async def test_prompt_none_with_nobody_signed_in_is_answered_with_login_required() -> None:
    event = await _decided(_listener(), prompt="none")

    sent = _location_query(event)
    assert (sent["error"], sent["state"]) == ("login_required", "xyz")


async def test_login_required_names_the_server_that_sent_it() -> None:
    # RFC 9207: the relying party refuses a callback without ``iss`` once the
    # provider announces it, so this refusal has to carry it like any other.
    event = await _decided(_listener(), prompt="none")

    assert _location_query(event)["iss"] == ISSUER


async def test_prompt_none_with_a_sign_in_in_progress_is_answered_with_login_required() -> None:
    # Its password is proven, but nobody is signed in until its second step
    # is taken, and no page may be shown to take it.
    event = await _decided(_listener(_in_progress()), prompt="none")

    sent = _location_query(event)
    assert (sent["error"], sent["state"]) == ("login_required", "xyz")


async def test_prompt_none_leaves_a_sign_in_in_progress_to_be_finished() -> None:
    storage = _holding(_in_progress())

    _ = await _decided(_listener_over(storage), prompt="none")

    assert isinstance(storage.get_token(), SignInInProgressToken)


async def test_prompt_none_with_a_sign_in_in_progress_within_max_age_is_still_refused() -> None:
    event = await _decided(_listener(_in_progress(_NOW - 10)), prompt="none", max_age="60")

    assert _location_query(event)["error"] == "login_required"


async def test_prompt_none_with_the_end_user_signed_in_goes_on() -> None:
    event = await _decided(_listener(_signed_in(_NOW)), prompt="none")

    assert event.response is None


async def test_prompt_none_with_a_remembered_end_user_goes_on() -> None:
    event = await _decided(_listener(_remembered()), prompt="none")

    assert event.response is None


async def test_the_newest_proof_is_the_sign_in_max_age_measures() -> None:
    event = await _decided(
        _listener(_signed_in(_NOW - 3600, _NOW - 10)), prompt="none", max_age="60"
    )

    assert event.response is None


async def test_a_sign_in_proving_nothing_is_too_old_for_any_max_age() -> None:
    event = await _decided(_listener(_signed_in()), prompt="none", max_age="3600")

    assert _location_query(event)["error"] == "login_required"


async def test_a_remembered_sign_in_is_too_old_for_any_max_age() -> None:
    event = await _decided(_listener(_remembered()), prompt="none", max_age="3600")

    assert _location_query(event)["error"] == "login_required"


async def test_a_sign_in_older_than_max_age_is_too_old_for_prompt_none() -> None:
    event = await _decided(_listener(_signed_in(_NOW - 61)), prompt="none", max_age="60")

    assert _location_query(event)["error"] == "login_required"


# A request asking for a sign-in made again


async def test_prompt_login_sends_a_signed_in_end_user_to_sign_in_again() -> None:
    event, _ = await _decided_in_a_session(_listener(_signed_in(_NOW)), prompt="login")

    assert _sent_to_sign_in(event)


async def test_prompt_login_leaves_the_end_user_signed_in_until_they_sign_in_again() -> None:
    signed_in = _signed_in(_NOW)
    storage = _holding(signed_in)

    _ = await _decided_in_a_session(_listener_over(storage), prompt="login")

    assert storage.get_token() is signed_in


async def test_prompt_login_keeps_the_request_to_return_to_without_login() -> None:
    _, session = await _decided_in_a_session(
        _listener(_signed_in(_NOW)), prompt="login consent", nonce="n-1"
    )

    kept = await _kept_to_return_to(session)
    assert (kept["prompt"], kept["nonce"], kept["state"]) == ("consent", "n-1", "xyz")


async def test_prompt_login_marks_the_re_authentication_it_asks_for() -> None:
    _, session = await _decided_in_a_session(_listener(_signed_in(_NOW)), prompt="login")

    assert await _re_authentication_asked_for(session) == RE_AUTHENTICATION_PROMPT_LOGIN


async def test_prompt_login_with_nobody_signed_in_marks_the_re_authentication_too() -> None:
    event, session = await _decided_in_a_session(_listener(), prompt="login")

    assert _sent_to_sign_in(event)
    assert await _re_authentication_asked_for(session) == RE_AUTHENTICATION_PROMPT_LOGIN


async def test_prompt_login_abandons_a_sign_in_in_progress() -> None:
    # Finishing the second step of a sign-in begun earlier would let that
    # older password stand in for the fresh sign-in the client asked for.
    storage = _holding(_in_progress())

    event, session = await _decided_in_a_session(_listener_over(storage), prompt="login")

    assert storage.get_token() is None
    assert _sent_to_sign_in(event)
    assert await _re_authentication_asked_for(session) == RE_AUTHENTICATION_PROMPT_LOGIN
    assert "prompt" not in await _kept_to_return_to(session)


async def test_max_age_zero_sends_an_end_user_signed_in_this_very_second_to_sign_in() -> None:
    # OpenID Connect Core errata: max_age=0 asks what prompt=login asks.
    event, session = await _decided_in_a_session(_listener(_signed_in(_NOW)), max_age="0")

    assert _sent_to_sign_in(event)
    assert await _re_authentication_asked_for(session) == RE_AUTHENTICATION_PROMPT_LOGIN


async def test_max_age_zero_is_left_out_of_the_request_to_return_to() -> None:
    _, session = await _decided_in_a_session(
        _listener(_signed_in(_NOW)),
        max_age="0",
        nonce="n-1",
    )

    kept = await _kept_to_return_to(session)
    assert "max_age" not in kept
    assert "prompt" not in kept
    assert (kept["nonce"], kept["state"]) == ("n-1", "xyz")


async def test_max_age_zero_abandons_a_sign_in_in_progress() -> None:
    storage = _holding(_in_progress())

    _ = await _decided_in_a_session(_listener_over(storage), max_age="0")

    assert storage.get_token() is None


async def test_max_age_zero_is_too_old_for_prompt_none_whenever_the_sign_in_was() -> None:
    event = await _decided(_listener(_signed_in(_NOW)), prompt="none", max_age="0")

    assert _location_query(event)["error"] == "login_required"


async def test_prompt_login_abandons_a_sign_in_in_progress_however_recent() -> None:
    storage = _holding(_in_progress(_NOW))

    _ = await _decided_in_a_session(_listener_over(storage), prompt="login", max_age="600")

    assert storage.get_token() is None


async def test_a_re_login_with_no_session_to_return_to_names_the_stateless_firewall() -> None:
    with pytest.raises(InvalidConfigurationError, match="stateless") as raised:
        _ = await _decided(_listener(_signed_in(_NOW)), prompt="login")

    assert '"main"' in str(raised.value)


# No prompt, or prompt=consent


async def test_a_sign_in_within_max_age_goes_on() -> None:
    event = await _decided(_listener(_signed_in(_NOW - 60)), max_age="60")

    assert event.response is None


async def test_prompt_consent_with_the_end_user_signed_in_goes_on() -> None:
    event = await _decided(_listener(_signed_in(_NOW - 3600)), prompt="consent")

    assert event.response is None


async def test_a_sign_in_older_than_max_age_is_made_again() -> None:
    signed_in = _signed_in(_NOW - 61)
    storage = _holding(signed_in)

    event, session = await _decided_in_a_session(_listener_over(storage), max_age="60")

    assert _sent_to_sign_in(event)
    assert storage.get_token() is signed_in
    assert await _re_authentication_asked_for(session) == RE_AUTHENTICATION_MAX_AGE
    assert (await _kept_to_return_to(session))["max_age"] == "60"


async def test_a_remembered_sign_in_is_made_again_for_any_max_age() -> None:
    event, session = await _decided_in_a_session(
        _listener(_remembered()), prompt="consent", max_age="3600"
    )

    assert _sent_to_sign_in(event)
    assert await _re_authentication_asked_for(session) == RE_AUTHENTICATION_MAX_AGE


async def test_prompt_consent_leaves_a_sign_in_in_progress_to_the_steps_after_it() -> None:
    # Its second step is taken after this one, and the request comes back
    # here once it is, when its age is decided again.
    storage = _holding(_in_progress(_NOW - 3600))

    event = await _decided(_listener_over(storage), prompt="consent")

    assert event.response is None
    assert isinstance(storage.get_token(), SignInInProgressToken)


async def test_a_sign_in_in_progress_within_max_age_goes_on_to_be_finished() -> None:
    storage = _holding(_in_progress(_NOW - 60))

    event = await _decided(_listener_over(storage), max_age="60")

    assert event.response is None
    assert isinstance(storage.get_token(), SignInInProgressToken)


async def test_a_sign_in_in_progress_older_than_max_age_is_started_again() -> None:
    # Finishing it would end in a sign-in older than the client accepts.
    storage = _holding(_in_progress(_NOW - 61))

    event, session = await _decided_in_a_session(
        _listener_over(storage), prompt="consent", max_age="60"
    )

    assert storage.get_token() is None
    assert _sent_to_sign_in(event)
    assert await _re_authentication_asked_for(session) == RE_AUTHENTICATION_MAX_AGE
    assert (await _kept_to_return_to(session))["prompt"] == "consent"


async def test_nobody_signed_in_is_sent_to_sign_in_with_no_re_authentication_marked() -> None:
    # A first sign-in is fresh whatever the max_age; nothing is being redone.
    event, session = await _decided_in_a_session(_listener(), max_age="60")

    assert _sent_to_sign_in(event)
    assert await _re_authentication_asked_for(session) is None
    assert (await _kept_to_return_to(session))["max_age"] == "60"


async def test_prompt_consent_with_nobody_signed_in_is_sent_to_sign_in() -> None:
    event, session = await _decided_in_a_session(_listener(), prompt="consent")

    assert _sent_to_sign_in(event)
    assert await _re_authentication_asked_for(session) is None


# The return trip of a sign-in the client demanded


@pytest.mark.parametrize(
    ("asked", "signed_in_at"),
    [
        ({"prompt": "login"}, _NOW - 30),
        ({"max_age": "0"}, _NOW - 30),
        ({"max_age": "60"}, _NOW - 61),
    ],
    ids=["prompt-login", "max-age-zero", "max-age-exceeded"],
)
async def test_the_request_returning_from_a_demanded_sign_in_carries_when_it_was_demanded(
    asked: dict[str, str],
    signed_in_at: int,
) -> None:
    storage = _holding(_signed_in(signed_in_at))
    _, session = await _decided_in_a_session(_listener_over(storage), **asked)
    storage.set_token(_signed_in(signed_in_at, _NOW + 1))

    event, demand = await _returned(storage, session)

    assert event.response is None
    assert demand.get_asked_at() == _NOW


async def test_a_consent_form_posting_the_request_back_carries_the_demand_too() -> None:
    storage = _holding(_signed_in(_NOW - 30))
    _, session = await _decided_in_a_session(_listener_over(storage), prompt="login")
    storage.set_token(_signed_in(_NOW + 1))

    _, demand = await _returned(storage, session, await _posted_back(session))

    assert demand.get_asked_at() == _NOW


async def test_a_consent_form_posting_back_the_request_honoured_carries_the_demand() -> None:
    # The request kept, honoured, answers with the consent page; the form
    # posting it back is the same sign-in.
    storage = _holding(_signed_in(_NOW - 30))
    _, session = await _decided_in_a_session(_listener_over(storage), prompt="login")
    storage.set_token(_signed_in(_NOW + 1))
    _ = await _returned(storage, session)

    _, demand = await _returned(storage, session, await _posted_back(session))

    assert demand.get_asked_at() == _NOW


async def test_a_consent_form_posting_the_request_back_ends_the_demand() -> None:
    storage = _holding(_signed_in(_NOW - 30))
    _, session = await _decided_in_a_session(_listener_over(storage), prompt="login")
    storage.set_token(_signed_in(_NOW + 1))
    _ = await _returned(storage, session)

    _ = await _returned(storage, session, await _posted_back(session))

    assert await kept_demand(session) is None


async def test_a_second_identical_request_after_the_honoured_one_is_a_plain_request() -> None:
    storage = _holding(_signed_in(_NOW - 30))
    _, session = await _decided_in_a_session(_listener_over(storage), prompt="login")
    storage.set_token(_signed_in(_NOW + 1))
    _ = await _returned(storage, session)

    event, demand = await _returned(storage, session)

    assert event.response is None
    assert demand.get_asked_at() is None
    assert await kept_demand(session) is None


async def test_the_request_returning_with_its_parameters_reordered_carries_the_demand() -> None:
    storage = _holding(_signed_in(_NOW - 30))
    _, session = await _decided_in_a_session(_listener_over(storage), prompt="login")
    storage.set_token(_signed_in(_NOW + 1))
    target = await get_target_path(session, _FIREWALL)
    assert target is not None
    reordered = urlencode(list(reversed(parse_qsl(urlsplit(target).query))))

    _, demand = await _returned(storage, session, _requested(f"/authorize?{reordered}"))

    assert demand.get_asked_at() == _NOW


async def test_a_request_returning_without_signing_in_again_is_sent_to_sign_in_again() -> None:
    # Back on the request kept, the end-user never made the sign-in the
    # client demanded: it is still owed.
    storage = _holding(_signed_in(_NOW - 30))
    _, session = await _decided_in_a_session(_listener_over(storage), prompt="login")
    target = await get_target_path(session, _FIREWALL)
    _ = await session.remove(SecurityRequestAttributes.RE_AUTHENTICATION_ATTRIBUTE)

    event, demand = await _returned(storage, session)

    assert _sent_to_sign_in(event)
    assert demand.get_asked_at() is None
    assert await _re_authentication_asked_for(session) == RE_AUTHENTICATION_PROMPT_LOGIN
    assert await get_target_path(session, _FIREWALL) == target


async def test_a_proof_made_the_second_the_demand_was_made_does_not_honour_it() -> None:
    # Proofs are whole seconds: one made the second the demand was made may
    # as well have come before it.
    storage = _holding(_signed_in(_NOW - 30))
    _, session = await _decided_in_a_session(_listener_over(storage), prompt="login")
    storage.set_token(_signed_in(_NOW - 30, _NOW))

    event, demand = await _returned(storage, session)

    assert _sent_to_sign_in(event)
    assert demand.get_asked_at() is None


async def test_a_proof_made_a_second_after_the_demand_honours_it() -> None:
    storage = _holding(_signed_in(_NOW - 30))
    _, session = await _decided_in_a_session(_listener_over(storage), prompt="login")
    storage.set_token(_signed_in(_NOW - 30, _NOW + 1))

    event, demand = await _returned(storage, session)

    assert event.response is None
    assert demand.get_asked_at() == _NOW


async def test_another_request_of_the_session_carries_no_demand() -> None:
    storage = _holding(_signed_in(_NOW - 30))
    _, session = await _decided_in_a_session(_listener_over(storage), prompt="login")
    storage.set_token(_signed_in(_NOW + 1))

    event, demand = await _returned(storage, session, _authorize(state="another"))

    assert event.response is None
    assert demand.get_asked_at() is None


async def test_a_first_sign_in_leaves_no_demand_to_return_to() -> None:
    # Nobody was signed in: no proof of theirs is carried over to the new one.
    storage = _holding(None)
    _, session = await _decided_in_a_session(_listener_over(storage), max_age="60")
    storage.set_token(_signed_in(_NOW))

    event, demand = await _returned(storage, session)

    assert event.response is None
    assert demand.get_asked_at() is None


async def test_a_request_on_a_firewall_keeping_no_session_carries_no_demand() -> None:
    demand = ReAuthenticationDemand()

    event = RequestEvent(_authorize(), {})
    await _listener_over(_holding(_signed_in(_NOW)), demand).authenticate(event)

    assert event.response is None
    assert demand.get_asked_at() is None


# Refusals the endpoint would answer


async def test_a_refused_request_is_answered_as_the_endpoint_answers_it() -> None:
    event = await _decided(_listener(), prompt="none", redirect_uri="https://attacker.test/")

    assert event.response is not None
    assert "location" not in event.response.headers
    assert event.response.status_code in {400, 401}


def _posted(content_type: str, **fields: str) -> ServerRequestInterface:
    request = ServerRequest("POST", "/authorize", {"Content-Type": content_type})
    return request.with_parsed_body(fields)


async def test_a_prompt_posted_in_a_form_is_decided_as_one_in_the_query_is() -> None:
    posted = _posted(
        "application/x-www-form-urlencoded",
        response_type="code",
        client_id="my-client",
        redirect_uri=_REDIRECT_URI,
        scope="openid",
        state="xyz",
        prompt="none",
    )
    event = RequestEvent(posted, {})

    await _listener().authenticate(event)

    assert _location_query(event)["error"] == "login_required"


async def test_a_request_posted_as_no_form_is_refused_as_the_endpoint_refuses_it() -> None:
    event = RequestEvent(_posted("application/json", prompt="none"), {})

    await _listener().authenticate(event)

    assert event.response is not None
    assert event.response.status_code == 400
    assert "location" not in event.response.headers


def test_it_is_described_by_its_type_alone() -> None:
    assert repr(_listener()) == "OpenIdPromptListener()"
