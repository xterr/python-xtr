"""The OIDC login factory builds the provider services and the login."""

from __future__ import annotations

import json
from collections.abc import Hashable, Mapping
from dataclasses import replace
from typing import TYPE_CHECKING, cast, final

import pytest
from joserfc.jwk import KeySet, RSAKey
from xtr_clock import ClockInterface, MockClock
from xtr_http_kernel.bridge import ResponseFactory
from xtr_security_core import TokenStorage
from xtr_security_core.user.user_provider_interface import UserProviderInterface

from tests.support.builders import NO_PEERS, with_peers
from xtr_security.bundle import (
    OidcBackChannelLogoutConfig,
    OidcEndSessionConfig,
    OidcLoginConfig,
    OidcTokenGeneratorConfig,
    TokenEndpointAuthMethod,
    firewall_dispatcher_name,
)
from xtr_security.exception import InvalidConfigurationError
from xtr_security.factory import AuthenticatorFactoryInterface, OidcLoginFactory
from xtr_security.factory.oidc_login_factory import (
    oidc_token_generate_command_factory,
    oidc_token_refresh_listener_name,
)

if TYPE_CHECKING:
    from collections.abc import Awaitable, Callable

    from xtr_dependency_injection import ContainerBuilder, ServiceKey
    from xtr_security_http.oidc import OidcDiscovery

pytestmark = pytest.mark.anyio


def _login(  # noqa: PLR0913 -- a test helper gathering one login's knobs
    *,
    token_endpoint_auth_method: TokenEndpointAuthMethod = (
        "client_secret_basic"  # noqa: S107 -- a method name, not a secret
    ),
    client_secret: str | None = "secret",  # noqa: S107 -- a stand-in, not a credential
    client_authentication_keyset: str | None = None,
    certificate_options: Mapping[str, str] | None = None,
    signature_verifier_algorithms: tuple[str, ...] | None = None,
    token_generator: OidcTokenGeneratorConfig | None = None,
    backchannel_logout: OidcBackChannelLogoutConfig | None = None,
    end_session: OidcEndSessionConfig | None = None,
) -> OidcLoginConfig:
    """A login against a stand-in provider, carrying the usual secret."""
    return OidcLoginConfig(
        issuer="https://issuer.example",
        client_id="shop",
        client_secret=client_secret,
        token_endpoint_auth_method=token_endpoint_auth_method,
        client_authentication_keyset=client_authentication_keyset,
        certificate_options=certificate_options,
        signature_verifier_algorithms=signature_verifier_algorithms,
        token_generator=token_generator,
        backchannel_logout=backchannel_logout,
        end_session=end_session,
    )


def _generator(key: RSAKey) -> OidcTokenGeneratorConfig:
    """A generator signing with ``key``."""
    return OidcTokenGeneratorConfig(
        algorithms=("RS256",),
        keyset=json.dumps(KeySet([key]).as_dict(private=True)),
        audience="shop-api",
        issuers=("https://issuer.example",),
    )


def _async(target: Callable[..., object]) -> Callable[..., Awaitable[object]]:
    """Narrow a registered factory the container would await."""
    return cast("Callable[..., Awaitable[object]]", target)


@final
class _RecordingDefinition:
    """A stand-in definition handing back its key and recording the tags it gains."""

    def __init__(self, key: ServiceKey, tags: list[tuple[str, dict[str, object]]]) -> None:
        self.key = key
        self._tags = tags

    def add_tag(self, name: str, **attributes: object) -> _RecordingDefinition:
        self._tags.append((name, dict(attributes)))
        return self

    def set_argument(self, name: str, value: object, /) -> _RecordingDefinition:
        del name, value
        return self


@final
class _RecordingConfigurator:
    """A stand-in configurator recording every ``set``, ``alias`` and tag the factory makes."""

    def __init__(self) -> None:
        self.by_qualifier: dict[Hashable, Callable[..., object]] = {}
        self.aliases: list[tuple[type, Hashable]] = []
        self.registered: list[tuple[Hashable, Callable[..., object]]] = []
        self.tags: dict[Hashable | None, list[tuple[str, dict[str, object]]]] = {}
        self.lifetimes: dict[Hashable | None, object | None] = {}

    def set(
        self,
        target: Callable[..., object],
        /,
        *,
        qualifier: Hashable | None = None,
        lifetime: object | None = None,
    ) -> _RecordingDefinition:
        self.by_qualifier[qualifier] = target
        self.lifetimes[qualifier] = lifetime
        self.registered.append((qualifier, target))
        tags: list[tuple[str, dict[str, object]]] = []
        self.tags[qualifier] = tags
        return _RecordingDefinition(cast("ServiceKey", (object, qualifier)), tags)

    def alias(
        self,
        alias_type: type,
        target_type: type,
        /,
        *,
        alias_qualifier: Hashable | None = None,
        target_qualifier: Hashable | None = None,
    ) -> None:
        del target_type, target_qualifier
        self.aliases.append((alias_type, alias_qualifier))


def test_it_carries_its_interface_key_and_config() -> None:
    factory = OidcLoginFactory()

    assert AuthenticatorFactoryInterface in type(factory).__mro__
    assert factory.key == "oidc_login"
    assert factory.config_type is OidcLoginConfig
    assert isinstance(factory.priority, int)
    assert factory.entry_point_kind(_login()) == "real"


def test_a_login_without_a_user_provider_fails_the_build() -> None:
    with pytest.raises(InvalidConfigurationError):
        _ = OidcLoginFactory().create_authenticator(
            _RecordingConfigurator(),  # pyright: ignore[reportArgumentType]  # ty: ignore[invalid-argument-type]
            None,  # pyright: ignore[reportArgumentType]  # ty: ignore[invalid-argument-type]
            "api",
            _login(),
            None,
        )


def _create(
    config: OidcLoginConfig,
    builder: ContainerBuilder = NO_PEERS,
) -> _RecordingConfigurator:
    """Run the factory over ``config`` and return what it registered.

    The factory sees the bundles ``builder`` answers as active: none by default.
    """
    services = _RecordingConfigurator()
    _ = OidcLoginFactory().create_authenticator(
        services,  # pyright: ignore[reportArgumentType]  # ty: ignore[invalid-argument-type]
        builder,
        "api",
        config,
        (UserProviderInterface, "users"),
    )
    return services


def test_it_registers_every_provider_service_the_login_needs() -> None:
    services = _create(_login(signature_verifier_algorithms=("RS256",)))

    assert "api#oidc_discovery" in services.by_qualifier
    assert "api#oidc_http_client" in services.by_qualifier
    assert "api#oidc_id_token" in services.by_qualifier
    assert "api#oidc_signature_verifier" in services.by_qualifier
    assert "api#oidc_client" in services.by_qualifier
    assert "api#oidc_token_refresher" in services.by_qualifier
    assert oidc_token_refresh_listener_name("api") in services.by_qualifier
    assert "api#oidc_success_handler" in services.by_qualifier
    assert "api#oidc_failure_handler" in services.by_qualifier
    assert "api" in services.by_qualifier
    assert "api#oidc_token_generator" not in services.by_qualifier
    from xtr_security_http import FirewallListenerInterface

    assert (FirewallListenerInterface, oidc_token_refresh_listener_name("api")) in services.aliases


def test_the_authenticator_is_built_per_request() -> None:
    services = _create(_login(signature_verifier_algorithms=("RS256",)))

    assert services.lifetimes["api"] == "scoped"


def test_no_verifier_is_registered_without_algorithms() -> None:
    services = _create(_login())

    assert "api#oidc_signature_verifier" not in services.by_qualifier


def test_a_configured_generator_registers_under_the_firewalls_name() -> None:
    key = RSAKey.generate_key(2048)
    services = _create(_login(token_generator=_generator(key)))

    from xtr_security_http.access_token.oidc import OidcTokenGenerator

    # The generator registers under the firewall's own name — the qualifier
    # the token-generate command collects its generators by — beside the
    # authenticator, which carries the same qualifier under its own type.
    registered = [target for qualifier, target in services.registered if qualifier == "api"]
    assert len(registered) == 2
    generator = next(
        target
        for target in registered
        if target.__annotations__.get("return") is OidcTokenGenerator
    )

    built = generator(clock=None)
    assert isinstance(built, OidcTokenGenerator)
    token = built.generate("alice")
    assert isinstance(token, str)
    assert token


@pytest.mark.parametrize("clock_active", [True, False], ids=["clock-active", "no-clock"])
def test_every_service_reading_the_time_reads_the_applications_clock_when_it_has_one(
    clock_active: bool,
) -> None:
    from xtr_security_http.access_token.oidc import OidcTokenGenerator
    from xtr_security_http.authenticator.oidc_login_authenticator import OidcLoginAuthenticator
    from xtr_security_http.oidc import (
        OidcClient,
        OidcIdToken,
        OidcLogoutToken,
        OidcSignatureVerifier,
        OidcTokenRefresher,
    )

    reading_the_time = {
        OidcClient,
        OidcIdToken,
        OidcLoginAuthenticator,
        OidcLogoutToken,
        OidcSignatureVerifier,
        OidcTokenGenerator,
        OidcTokenRefresher,
    }
    services = _create(
        _login(
            signature_verifier_algorithms=("RS256",),
            token_generator=_generator(RSAKey.generate_key(2048)),
            backchannel_logout=OidcBackChannelLogoutConfig(route="/logout/provider"),
        ),
        with_peers("clock") if clock_active else NO_PEERS,
    )

    clocks = {
        cast("type", target.__annotations__["return"]): target.__annotations__.get("clock")
        for _qualifier, target in services.registered
        if target.__annotations__.get("return") in reading_the_time
    }

    # Required, not optional: the container leaves an optional parameter at its default.
    expected = ClockInterface if clock_active else None
    assert clocks == dict.fromkeys(reading_the_time, expected)


async def test_the_registered_factories_build_the_real_services() -> None:
    from xtr_security_http import HttpUtils, OidcTokenRefreshListener
    from xtr_security_http.authentication import (
        DefaultAuthenticationFailureHandler,
        DefaultAuthenticationSuccessHandler,
    )
    from xtr_security_http.authenticator.oidc_login_authenticator import OidcLoginAuthenticator
    from xtr_security_http.oidc import (
        OidcClient,
        OidcDiscovery,
        OidcIdToken,
        OidcSignatureVerifier,
        OidcTokenRefresher,
    )

    services = _create(_login(signature_verifier_algorithms=("RS256",)))
    http_utils = HttpUtils(ResponseFactory())
    provider = cast("UserProviderInterface", object())
    http_client = services.by_qualifier["api#oidc_http_client"]()
    discovery = services.by_qualifier["api#oidc_discovery"](http_client=http_client)
    id_token = services.by_qualifier["api#oidc_id_token"](clock=None)
    verifier = services.by_qualifier["api#oidc_signature_verifier"](
        discovery=discovery,
        http_client=http_client,
        clock=None,
    )
    client = await _async(services.by_qualifier["api#oidc_client"])(
        discovery=discovery,
        http_client=http_client,
        clock=None,
    )
    refresher = services.by_qualifier["api#oidc_token_refresher"](
        client=client,
        discovery=discovery,
        id_token=id_token,
        clock=None,
        verifier=verifier,
    )
    listener = services.by_qualifier[oidc_token_refresh_listener_name("api")](
        storage=TokenStorage(),
        refresher=refresher,
    )
    success = services.by_qualifier["api#oidc_success_handler"](http_utils=http_utils)
    failure = services.by_qualifier["api#oidc_failure_handler"](http_utils=http_utils)
    authenticator = await _async(services.by_qualifier["api"])(
        http_utils=http_utils,
        provider=provider,
        client=client,
        discovery=discovery,
        id_token=id_token,
        success=success,
        failure=failure,
        clock=None,
        verifier=verifier,
        dispatcher=None,
    )

    assert isinstance(discovery, OidcDiscovery)
    assert isinstance(id_token, OidcIdToken)
    assert isinstance(verifier, OidcSignatureVerifier)
    assert isinstance(client, OidcClient)
    assert isinstance(refresher, OidcTokenRefresher)
    assert isinstance(listener, OidcTokenRefreshListener)
    assert isinstance(success, DefaultAuthenticationSuccessHandler)
    assert isinstance(failure, DefaultAuthenticationFailureHandler)
    assert isinstance(authenticator, OidcLoginAuthenticator)


def test_the_provider_client_carries_an_explicit_timeout_and_connection_limit() -> None:
    from xtr_http_client import HttpxHttpClient

    from xtr_security.factory._oidc_provider_services import (
        _DISCOVERY_MAX_CONNECTIONS,
        _DISCOVERY_TIMEOUT,
    )

    services = _create(_login())

    client = services.by_qualifier["api#oidc_http_client"]()

    assert isinstance(client, HttpxHttpClient)
    assert client._default_options["timeout"] == _DISCOVERY_TIMEOUT
    assert client._clients._max_connections == _DISCOVERY_MAX_CONNECTIONS


async def test_every_provider_reader_fetches_through_the_firewalls_client() -> None:
    services = _create(_login(signature_verifier_algorithms=("RS256",)))
    http_client = object()

    discovery = services.by_qualifier["api#oidc_discovery"](http_client=http_client)
    verifier = services.by_qualifier["api#oidc_signature_verifier"](
        discovery=discovery,
        http_client=http_client,
        clock=None,
    )
    client = await _async(services.by_qualifier["api#oidc_client"])(
        discovery=discovery,
        http_client=http_client,
        clock=None,
    )

    assert [reader._http_client for reader in (discovery, verifier, client)] == [  # pyright: ignore[reportAttributeAccessIssue, reportUnknownMemberType]  # ty: ignore[unresolved-attribute]
        http_client,
        http_client,
        http_client,
    ]


async def _built_login(config: OidcLoginConfig) -> object:
    """Build the login authenticator ``config`` registers, over stand-in collaborators."""
    from xtr_security_http import HttpUtils

    services = _create(config)
    stand_in = object()
    return await _async(services.by_qualifier["api"])(
        http_utils=HttpUtils(ResponseFactory()),
        provider=stand_in,
        client=stand_in,
        discovery=stand_in,
        id_token=stand_in,
        success=stand_in,
        failure=stand_in,
        clock=None,
        dispatcher=None,
    )


async def test_a_configured_redirect_uri_reaches_the_login() -> None:
    from xtr_security_http.authenticator.oidc_login_authenticator import OidcLoginAuthenticator

    configured = OidcLoginConfig(
        issuer="https://issuer.example",
        client_id="shop",
        client_secret="secret",
        redirect_uri="https://shop.example/oidc/callback",
    )

    authenticator = await _built_login(configured)

    assert isinstance(authenticator, OidcLoginAuthenticator)
    assert authenticator._options.redirect_uri == "https://shop.example/oidc/callback"


async def test_without_a_redirect_uri_the_login_anchors_its_check_path() -> None:
    from xtr_security_http.authenticator.oidc_login_authenticator import OidcLoginAuthenticator

    authenticator = await _built_login(_login())

    assert isinstance(authenticator, OidcLoginAuthenticator)
    assert authenticator._options.redirect_uri is None


async def _failed_login_sent_to(config: OidcLoginConfig) -> str:
    """Return where the failure handler ``config`` registers sends a failed callback."""
    from xtr_security_core.exception import AuthenticationError
    from xtr_security_http import DefaultAuthenticationFailureHandler, HttpUtils

    from tests.support.messages import make_message

    services = _create(config)
    failure = services.by_qualifier["api#oidc_failure_handler"](
        http_utils=HttpUtils(ResponseFactory()),
    )
    assert isinstance(failure, DefaultAuthenticationFailureHandler)

    answered = await failure.on_authentication_failure(
        make_message(path="/oidc/callback"),
        AuthenticationError("Invalid OIDC state parameter."),
    )

    return answered.get_header_line("location")


async def test_a_failed_login_is_sent_to_the_configured_failure_path() -> None:
    configured = OidcLoginConfig(
        issuer="https://issuer.example",
        client_id="shop",
        client_secret="secret",
        failure_path="/sign-in-failed",
    )

    assert await _failed_login_sent_to(configured) == "/sign-in-failed"


async def test_without_a_failure_path_a_failed_login_is_sent_to_the_login_page() -> None:
    assert await _failed_login_sent_to(_login()) == "/login"


_SPA = "https://app.example.com"


async def _successful_login_sent_to(config: OidcLoginConfig, kept: str | None) -> str:
    """Return where the success handler ``config`` registers sends a callback.

    ``kept`` is the page the firewall kept for the return trip, or ``None``.
    """
    from xtr_http_foundation import MemorySessionStorage, Session
    from xtr_security_core.authentication.token.null_token import NullToken
    from xtr_security_http import DefaultAuthenticationSuccessHandler, HttpUtils
    from xtr_security_http._security_state import security_state_of
    from xtr_security_http.security_request_attributes import SecurityRequestAttributes
    from xtr_security_http.util import save_target_path

    from tests.support.messages import make_message

    session = Session(MemorySessionStorage())
    if kept is not None:
        await save_target_path(session, "api", kept)
    bag: dict[str, object] = {}
    security_state_of(bag).attributes[SecurityRequestAttributes.SESSION] = session
    callback = make_message(path="/oidc/callback").with_attribute(
        SecurityRequestAttributes.STATE_BAG, bag
    )
    success = _create(config).by_qualifier["api#oidc_success_handler"](
        http_utils=HttpUtils(ResponseFactory()),
    )
    assert isinstance(success, DefaultAuthenticationSuccessHandler)

    answered = await success.on_authentication_success(callback, NullToken())

    assert answered is not None
    return answered.get_header_line("location")


def _login_to(**targets: object) -> OidcLoginConfig:
    """A login against a stand-in provider, its target settings ``targets``."""
    return replace(_login(), **targets)


async def test_a_callback_no_page_was_kept_for_lands_on_the_configured_default() -> None:
    assert await _successful_login_sent_to(_login_to(default_target_path=_SPA), None) == _SPA


async def test_a_kept_page_outranks_the_configured_default() -> None:
    sent_to = await _successful_login_sent_to(_login_to(default_target_path=_SPA), "/account")

    assert sent_to == "/account"


async def test_always_using_the_default_outranks_a_kept_page() -> None:
    config = _login_to(default_target_path=_SPA, always_use_default_target_path=True)

    assert await _successful_login_sent_to(config, "/account") == _SPA


@final
class _OptionsRecordingHandler:
    """An application's handler recording the options and the firewall it is configured with."""

    def __init__(self) -> None:
        # Shared with the wrapper's shallow copy, which is the one configured.
        self.received: list[tuple[str, object]] = []

    def set_options(self, options: Mapping[str, object]) -> None:
        self.received.append(("options", dict(options)))

    def set_firewall_name(self, firewall_name: str) -> None:
        self.received.append(("firewall", firewall_name))


def test_the_application_s_handlers_are_wrapped_and_handed_the_login_s_settings() -> None:
    from xtr_security_http import (
        CustomAuthenticationFailureHandler,
        CustomAuthenticationSuccessHandler,
    )

    application = _OptionsRecordingHandler()
    services = _create(
        _login_to(
            default_target_path=_SPA,
            failure_path="/sign-in-failed",
            success_handler=_OptionsRecordingHandler,
            failure_handler=_OptionsRecordingHandler,
        )
    )
    success_factory = services.by_qualifier["api#oidc_success_handler"]
    failure_factory = services.by_qualifier["api#oidc_failure_handler"]

    success = success_factory(handler=application)
    failure = failure_factory(handler=application)

    assert success_factory.__annotations__["handler"] is _OptionsRecordingHandler
    assert isinstance(success, CustomAuthenticationSuccessHandler)
    assert isinstance(failure, CustomAuthenticationFailureHandler)
    assert application.received == [
        ("options", {"default_target_path": _SPA, "always_use_default_target_path": False}),
        ("firewall", "api"),
        ("options", {"failure_path": "/sign-in-failed"}),
    ]


async def test_the_client_authenticates_by_the_configured_method() -> None:
    """A secret-bearing method builds the client without touching the provider."""
    services = _create(_login(token_endpoint_auth_method="client_secret_post"))

    client = await _async(services.by_qualifier["api#oidc_client"])(
        discovery=cast("OidcDiscovery", object()),
        http_client=object(),
        clock=None,
    )

    from xtr_security_http.oidc import OidcClient

    assert isinstance(client, OidcClient)


@final
class _AnnouncingDiscovery:
    """A stand-in discovery announcing its issuer to the assertion methods."""

    async def get_issuer(self) -> str:
        return "https://issuer.example"


async def test_the_assertion_methods_sign_for_the_announced_issuer() -> None:
    """The JWT-bearing methods build their assertion from the discovery's issuer."""
    from xtr_security_http.oauth2.client_authentication.client_secret_jwt import (
        ClientSecretJwt,
    )
    from xtr_security_http.oidc import OidcClient

    # The JWT-bearing method signs with the secret as its key, which the
    # length guard wants at least 32 bytes of.
    services = _create(
        _login(token_endpoint_auth_method="client_secret_jwt", client_secret="s" * 32)
    )

    client = await _async(services.by_qualifier["api#oidc_client"])(
        discovery=_AnnouncingDiscovery(),
        http_client=object(),
        clock=None,
    )

    assert isinstance(client, OidcClient)
    assert isinstance(client._client_authentication, ClientSecretJwt)


async def test_private_key_jwt_signs_with_the_configured_key() -> None:
    """The private-key method builds its assertion from the configured key set."""
    import json as _json

    from joserfc.jwk import KeySet as JoserfcKeySet
    from xtr_security_http.oauth2.client_authentication.private_key_jwt import (
        PrivateKeyJwt,
    )
    from xtr_security_http.oidc import OidcClient

    key = RSAKey.generate_key(2048, parameters={"kid": "k1"})
    services = _create(
        _login(
            token_endpoint_auth_method="private_key_jwt",
            client_authentication_keyset=_json.dumps(JoserfcKeySet([key]).as_dict(private=True)),
        )
    )

    client = await _async(services.by_qualifier["api#oidc_client"])(
        discovery=_AnnouncingDiscovery(),
        http_client=object(),
        clock=None,
    )

    assert isinstance(client, OidcClient)
    assert isinstance(client._client_authentication, PrivateKeyJwt)


async def test_the_tls_methods_carry_their_certificate_on_the_client() -> None:
    """The TLS pair builds with no arguments; the certificate rides the client."""
    from xtr_security_http.oauth2.client_authentication.self_signed_tls_client_auth import (
        SelfSignedTlsClientAuth,
    )
    from xtr_security_http.oauth2.client_authentication.tls_client_auth import (
        TlsClientAuth,
    )
    from xtr_security_http.oidc import OidcClient

    tls = _create(
        _login(
            token_endpoint_auth_method="tls_client_auth",
            client_secret=None,
            certificate_options={"local_cert": "cert.pem", "local_pk": "key.pem"},
        )
    )
    self_signed = _create(
        _login(token_endpoint_auth_method="self_signed_tls_client_auth", client_secret=None)
    )

    tls_client = await _async(tls.by_qualifier["api#oidc_client"])(
        discovery=_AnnouncingDiscovery(),
        http_client=object(),
        clock=None,
    )
    self_signed_client = await _async(self_signed.by_qualifier["api#oidc_client"])(
        discovery=_AnnouncingDiscovery(),
        http_client=object(),
        clock=None,
    )

    assert isinstance(tls_client, OidcClient)
    assert isinstance(tls_client._client_authentication, TlsClientAuth)
    assert isinstance(self_signed_client, OidcClient)
    assert isinstance(
        self_signed_client._client_authentication,
        SelfSignedTlsClientAuth,
    )


async def test_a_public_client_authenticates_with_nothing() -> None:
    """The public method builds the client with no endpoint authentication."""
    from xtr_security_http.oauth2.client_authentication import NoClientAuthentication
    from xtr_security_http.oidc import OidcClient

    services = _create(_login(token_endpoint_auth_method="none", client_secret=None))

    client = await _async(services.by_qualifier["api#oidc_client"])(
        discovery=_AnnouncingDiscovery(),
        http_client=object(),
        clock=None,
    )

    assert isinstance(client, OidcClient)
    assert isinstance(client._client_authentication, NoClientAuthentication)


def _handler_factories(services: _RecordingConfigurator) -> list[object]:
    """Return the factories building the back-channel logout handler."""
    from xtr_security.oidc_back_channel_logout_handler import OidcBackChannelLogoutHandler

    return [
        factory
        for _qualifier, factory in services.registered
        if factory.__annotations__.get("return") is OidcBackChannelLogoutHandler
    ]


def test_a_backchannel_logout_registers_its_services_and_listener() -> None:
    from xtr_security_http import CheckRefreshedUserEvent

    services = _create(
        _login(
            signature_verifier_algorithms=("RS256",),
            backchannel_logout=OidcBackChannelLogoutConfig(route="/logout/provider"),
        )
    )

    assert "api#oidc_ended_sessions" in services.by_qualifier
    assert "api#oidc_logout_token" in services.by_qualifier
    assert "api#oidc_back_channel_logout" in services.by_qualifier
    assert len(_handler_factories(services)) == 1
    assert "api#oidc_back_channel_logout_listener" in services.by_qualifier
    assert services.tags["api#oidc_back_channel_logout_listener"] == [
        ("event_dispatcher.listener", {"event": CheckRefreshedUserEvent})
    ]


def test_a_backchannel_logout_without_a_verifier_fails_the_build() -> None:
    with pytest.raises(InvalidConfigurationError, match="signature_verifier_algorithms"):
        _ = _create(_login(backchannel_logout=OidcBackChannelLogoutConfig()))


def test_no_backchannel_services_register_without_the_block() -> None:
    services = _create(_login(signature_verifier_algorithms=("RS256",)))

    assert "api#oidc_ended_sessions" not in services.by_qualifier
    assert "api#oidc_back_channel_logout_listener" not in services.by_qualifier
    assert _handler_factories(services) == []


def test_a_disabled_backchannel_logout_registers_nothing() -> None:
    services = _create(
        _login(
            signature_verifier_algorithms=("RS256",),
            backchannel_logout=OidcBackChannelLogoutConfig(enable=False),
        )
    )

    assert "api#oidc_ended_sessions" not in services.by_qualifier
    assert _handler_factories(services) == []


def test_an_end_session_listener_subscribes_on_the_firewalls_dispatcher() -> None:
    services = _create(
        _login(
            end_session=OidcEndSessionConfig(post_logout_redirect_path="/bye"),
        )
    )

    assert "api#oidc_end_session_listener" in services.by_qualifier
    assert services.tags["api#oidc_end_session_listener"] == [
        (
            "event_dispatcher.subscriber",
            {"dispatcher": firewall_dispatcher_name("api")},
        )
    ]


def test_no_end_session_listener_registers_without_the_block() -> None:
    services = _create(_login())

    assert "api#oidc_end_session_listener" not in services.by_qualifier


@pytest.mark.parametrize("clock_active", [True, False], ids=["clock-active", "no-clock"])
def test_the_token_command_is_handed_every_generator_and_the_applications_clock_when_it_has_one(
    clock_active: bool,
) -> None:
    from xtr_security_http.access_token.oidc import OidcTokenGenerator
    from xtr_security_http.command import OidcTokenGenerateCommand

    factory = oidc_token_generate_command_factory(clock_active=clock_active)

    # The generators are named as the container collects them, keyed by
    # qualifier; the clock is named plainly, and only while its bundle is
    # active: the container leaves a parameter annotated ``T | None`` alone.
    assert factory.__annotations__ == {
        "generators": Mapping[Hashable, OidcTokenGenerator],
        **({"clock": ClockInterface} if clock_active else {}),
        "return": OidcTokenGenerateCommand,
    }


def test_the_token_command_is_built_over_what_its_factory_is_handed() -> None:
    from xtr_security_http.access_token.oidc import OidcTokenGenerator

    key = RSAKey.generate_key(2048)
    generator = OidcTokenGenerator(
        ("RS256",), KeySet([key]), "shop-api", ("https://issuer.example",)
    )
    generators: dict[Hashable, OidcTokenGenerator] = {"api": generator}
    clock = MockClock()

    command = oidc_token_generate_command_factory(clock_active=True)(generators, clock)

    assert command._generators is generators
    assert command._clock is clock
