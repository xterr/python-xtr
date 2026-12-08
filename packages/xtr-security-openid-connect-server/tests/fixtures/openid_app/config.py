"""An ordinary deployment, and the one setting each of its environments changes.

The base configuration says nothing of the provider: the response type, the
redirect flow and the ``openid`` scope are the provider bundle's to put in
place. The environments below are what an application could write on top, each
named for what it changes, so a test serves exactly the deployment it is about.

The resource owner is established on ``/authorize`` by this deployment's own
access tokens, minted with the password flow: the cheapest arrangement that
still has a real signed-in user reach the consent event.

A token minted that way proves no credential of the end-user's, so the one
environment that has to know when they signed in has them sign in with a form
instead, on a stateful firewall.

The userinfo endpoint stands behind no firewall here, as it would in a
deployment that forgot one; the environment that reads claims puts the access
tokens' own firewall in front of it.

The environments deciding ``prompt`` and ``max_age`` list the provider's
prompt step in a firewall's chain: the form login's, which keeps a session to
return to after a re-login, or the access tokens' own, which keeps none.

One end-user of the form login, ``carol``, has a second step to take after
her password where the prompt is decided: ``second_step.py`` holds her
sign-in in progress once the password is proven. There, too, a login naming
``ONE_TIME_PASSWORD_PARAMETER`` proves a one-time password beside the
password, as a second factor taken in the same sign-in would.
"""

from __future__ import annotations

from dataclasses import replace
from datetime import timedelta
from typing import Final

from xtr_dependency_injection import configure, when
from xtr_security.bundle import (
    AccessControlConfig,
    FirewallConfig,
    FormLoginConfig,
    InMemoryUserProviderConfig,
    PlaintextHasherConfig,
    SecurityConfig,
)
from xtr_security_core.user.in_memory_user import InMemoryUser
from xtr_security_oauth2_server.bundle import (
    AuthorizationServerConfig,
    InMemoryPersistenceConfig,
    OAuth2AuthenticatorConfig,
    OAuth2ServerConfig,
    ScopesConfig,
)
from xtr_security_oauth2_server_core.response_types.bearer_token_response import BearerTokenResponse

from tests.fixtures.openid_app.services import ScopedIdentityProvider
from tests.support.encryption import ENCRYPTION_KEY
from tests.support.identity_provider import InMemoryIdentityProvider
from tests.support.signing import ISSUER, edwards_key, signing_key
from xtr_security_openid_connect_server.bundle import OpenIdConnectServerConfig

__all__ = [
    "ALGORITHM",
    "AUTH_CODE_BACK_ON_ENV",
    "BEARER_ANSWER_ENV",
    "DISCOVERY_ALGORITHM",
    "DISCOVERY_ENV",
    "ED448_ENV",
    "ED25519_ENV",
    "FORM_LOGIN_ENV",
    "HMAC_ENV",
    "IDENTITY_PROVIDER_ENV",
    "ID_TOKEN_TTL",
    "NO_METADATA_ENV",
    "NO_SCOPES_ENV",
    "ONE_TIME_PASSWORD_PARAMETER",
    "OPEN_PROOF_KEY_ENV",
    "PROMPT_ENV",
    "PROMPT_LISTENER",
    "SCOPED_IDENTITY_PROVIDER_ENV",
    "SECOND_STEP_USER_IDENTIFIER",
    "SECOND_STEP_USER_PASSWORD",
    "SECOND_USER_IDENTIFIER",
    "SECOND_USER_PASSWORD",
    "SHORT_ID_TOKEN_ENV",
    "STATELESS_PROMPT_ENV",
    "UNLISTED_PROMPT_ENV",
    "USERINFO_ENV",
    "USERINFO_SCOPES",
    "USER_IDENTIFIER",
    "USER_PASSWORD",
    "deciding_the_prompt_at_the_form_login",
    "deciding_the_prompt_without_a_session",
    "oauth2_server",
    "oauth2_server_without_scopes",
    "openid_connect_server_with_a_scoped_identity_provider",
    "openid_connect_server_with_identity_provider",
    "openid_connect_server_with_short_id_tokens",
    "openid_connect_server_with_the_stateless_login_firewall",
    "reading_claims_with_access_tokens",
    "security",
    "signing_in_with_a_form",
    "signing_over_ed448",
    "signing_over_ed25519",
    "signing_with_rsa",
    "with_the_bearer_answer_back",
    "with_the_claim_scopes",
    "with_the_redirect_flow_back_on",
    "without_metadata",
    "without_the_proof_key_requirement",
]

#: What this deployment signs with. Not the server's default ``RS256``, so an ID
#: token whose header says ``ES256`` can only have read it from here.
ALGORITHM: Final[str] = "ES256"

#: How long an ID token lasts where the deployment sets it.
ID_TOKEN_TTL: Final[timedelta] = timedelta(minutes=5)

#: The resource owner who signs in, and the credential that establishes them.
USER_IDENTIFIER: Final[str] = "alice"
USER_PASSWORD: Final[str] = "alices-password"

#: A second end-user, who signs in with the form after the first.
SECOND_USER_IDENTIFIER: Final[str] = "bob"
SECOND_USER_PASSWORD: Final[str] = "bobs-password"

#: An end-user whose sign-in has a second step to take after the password,
#: where the prompt is decided.
SECOND_STEP_USER_IDENTIFIER: Final[str] = "carol"
SECOND_STEP_USER_PASSWORD: Final[str] = "carols-password"

#: What a login names, where the prompt is decided, to prove a one-time
#: password beside the password.
ONE_TIME_PASSWORD_PARAMETER: Final[str] = "_one_time_password"

#: The environments, each named for the one setting it changes.
OPEN_PROOF_KEY_ENV: Final[str] = "open_proof_key"
SHORT_ID_TOKEN_ENV: Final[str] = "short_id_token"
IDENTITY_PROVIDER_ENV: Final[str] = "identity_provider"
AUTH_CODE_BACK_ON_ENV: Final[str] = "auth_code_back_on"
BEARER_ANSWER_ENV: Final[str] = "bearer_answer"
NO_METADATA_ENV: Final[str] = "no_metadata"
NO_SCOPES_ENV: Final[str] = "no_scopes"
FORM_LOGIN_ENV: Final[str] = "form_login"
UNLISTED_PROMPT_ENV: Final[str] = "unlisted_prompt"
HMAC_ENV: Final[str] = "hmac"
USERINFO_ENV: Final[str] = "userinfo"
SCOPED_IDENTITY_PROVIDER_ENV: Final[str] = "scoped_identity_provider"
PROMPT_ENV: Final[str] = "prompt"
STATELESS_PROMPT_ENV: Final[str] = "stateless_prompt"
DISCOVERY_ENV: Final[str] = "discovery"
ED25519_ENV: Final[str] = "ed25519"
ED448_ENV: Final[str] = "ed448"

#: The provider's prompt step, as a firewall's ``listeners`` names it.
PROMPT_LISTENER: Final[str] = "openid_connect_server#prompt_listener"

#: What the discovery environment signs with, named explicitly rather than
#: left to the server's default, so the document it publishes says it because
#: the deployment wrote it.
DISCOVERY_ALGORITHM: Final[str] = "RS256"

#: The scopes of the protocol's own claim sets the userinfo environment knows.
USERINFO_SCOPES: Final[tuple[str, ...]] = ("profile", "email")

#: What the firewall claims: the authorization endpoint, where a person is.
_PROTECTED: Final[str] = r"^/authorize"


def _described(scopes: ScopesConfig) -> OAuth2ServerConfig:
    """Return the deployment, knowing ``scopes``."""
    return OAuth2ServerConfig(
        authorization_server=AuthorizationServerConfig(
            private_key=signing_key(ALGORITHM).as_pem(private=True).decode("utf-8"),
            encryption_key=ENCRYPTION_KEY,
            encryption_key_type="key",
            issuer=ISSUER,
            signature_algorithm=ALGORITHM,
            enable_password_grant=True,
            enable_device_code_grant=False,
        ),
        scopes=scopes,
        persistence=InMemoryPersistenceConfig(),
    )


@configure
def oauth2_server() -> OAuth2ServerConfig:
    """Know one scope of the deployment's own; ``openid`` is the provider's to add."""
    return _described(ScopesConfig(available=("read",), default=("read",)))


@configure
@when(NO_SCOPES_ENV)
def oauth2_server_without_scopes() -> OAuth2ServerConfig:
    """Know no scope at all, which the authorization server reports when one is needed."""
    return _described(ScopesConfig())


@configure
@when(OPEN_PROOF_KEY_ENV)
def without_the_proof_key_requirement(config: OAuth2ServerConfig) -> OAuth2ServerConfig:
    """Let a client holding no secret redeem a code with no proof key."""
    return replace(
        config,
        authorization_server=replace(
            config.authorization_server,
            require_code_challenge_for_public_clients=False,
        ),
    )


@configure
@when(AUTH_CODE_BACK_ON_ENV)
def with_the_redirect_flow_back_on(config: OAuth2ServerConfig) -> OAuth2ServerConfig:
    """Turn the shipped redirect flow back on, after the provider turned it off."""
    return replace(
        config,
        authorization_server=replace(config.authorization_server, enable_auth_code_grant=True),
    )


@configure
@when(BEARER_ANSWER_ENV)
def with_the_bearer_answer_back(config: OAuth2ServerConfig) -> OAuth2ServerConfig:
    """Put the plain bearer answer back, after the provider named its own."""
    return replace(
        config,
        authorization_server=replace(
            config.authorization_server,
            response_type_class=BearerTokenResponse,
        ),
    )


@configure
@when(NO_METADATA_ENV)
def without_metadata(config: OAuth2ServerConfig) -> OAuth2ServerConfig:
    """Stop the authorization server describing itself."""
    return replace(
        config,
        authorization_server=replace(config.authorization_server, enable_metadata_endpoint=False),
    )


@configure
@when(DISCOVERY_ENV)
def signing_with_rsa(config: OAuth2ServerConfig) -> OAuth2ServerConfig:
    """Sign with an RSA key, naming its algorithm, as a typical provider does."""
    return replace(
        config,
        authorization_server=replace(
            config.authorization_server,
            private_key=signing_key(DISCOVERY_ALGORITHM).as_pem(private=True).decode("utf-8"),
            signature_algorithm=DISCOVERY_ALGORITHM,
        ),
    )


def _signing_with_eddsa(config: OAuth2ServerConfig, curve: str) -> OAuth2ServerConfig:
    """Return ``config`` signing with ``EdDSA``, over the key minted on ``curve``."""
    return replace(
        config,
        authorization_server=replace(
            config.authorization_server,
            private_key=edwards_key(curve).as_pem(private=True).decode("utf-8"),
            signature_algorithm="EdDSA",
        ),
    )


@configure
@when(ED25519_ENV)
def signing_over_ed25519(config: OAuth2ServerConfig) -> OAuth2ServerConfig:
    """Sign with ``EdDSA`` over an Ed25519 key, the curve the server mints a key on."""
    return _signing_with_eddsa(config, "Ed25519")


@configure
@when(ED448_ENV)
def signing_over_ed448(config: OAuth2ServerConfig) -> OAuth2ServerConfig:
    """Sign with ``EdDSA`` over an Ed448 key, which only a deployment brings for itself."""
    return _signing_with_eddsa(config, "Ed448")


@configure
@when(SHORT_ID_TOKEN_ENV)
def openid_connect_server_with_short_id_tokens() -> OpenIdConnectServerConfig:
    """Have an ID token last a few minutes rather than as long as its access token."""
    return OpenIdConnectServerConfig(id_token_ttl=ID_TOKEN_TTL)


@configure
@when(USERINFO_ENV, SCOPED_IDENTITY_PROVIDER_ENV)
def with_the_claim_scopes(config: OAuth2ServerConfig) -> OAuth2ServerConfig:
    """Know the scopes whose claims the userinfo endpoint reveals, beside the others."""
    return replace(
        config,
        scopes=replace(
            config.scopes,
            available=(*config.scopes.available, *USERINFO_SCOPES),
        ),
    )


@configure
@when(IDENTITY_PROVIDER_ENV, USERINFO_ENV, SCOPED_IDENTITY_PROVIDER_ENV)
def openid_connect_server_with_identity_provider() -> OpenIdConnectServerConfig:
    """Name where a signed-in user's claims come from, and a scope of the deployment's own."""
    return OpenIdConnectServerConfig(
        identity_provider=InMemoryIdentityProvider,
        claim_sets={"company": ("company_id",)},
    )


@configure
@when(SCOPED_IDENTITY_PROVIDER_ENV)
def openid_connect_server_with_a_scoped_identity_provider(
    config: OpenIdConnectServerConfig,
) -> OpenIdConnectServerConfig:
    """Find a signed-in user's claims through a provider over the request's unit of work."""
    return replace(config, identity_provider=ScopedIdentityProvider)


@configure
def security() -> SecurityConfig:
    """Establish the resource owner on ``/authorize`` with this server's access tokens."""
    return SecurityConfig(
        providers={
            "users": InMemoryUserProviderConfig(users={USER_IDENTIFIER: {"roles": ["ROLE_USER"]}}),
        },
        firewalls={
            "api": FirewallConfig(
                pattern=_PROTECTED,
                provider="users",
                authenticators=(OAuth2AuthenticatorConfig(),),
            ),
        },
        access_control=(AccessControlConfig(path=_PROTECTED, attribute="IS_AUTHENTICATED"),),
    )


@configure
@when(USERINFO_ENV, SCOPED_IDENTITY_PROVIDER_ENV)
def reading_claims_with_access_tokens(config: SecurityConfig) -> SecurityConfig:
    """Put this server's access tokens in front of the userinfo endpoint.

    Nothing demands a token there: the endpoint itself refuses a request
    carrying none, which is what a deployment without this firewall relies on.
    """
    return replace(
        config,
        firewalls={
            **config.firewalls,
            "userinfo": FirewallConfig(
                pattern=r"^/userinfo",
                provider="users",
                authenticators=(OAuth2AuthenticatorConfig(),),
            ),
        },
    )


@configure
@when(HMAC_ENV)
def signing_with_a_shared_secret(config: OAuth2ServerConfig) -> OAuth2ServerConfig:
    """Sign with an HMAC algorithm, which a relying party could forge ID tokens with."""
    return replace(
        config,
        authorization_server=replace(config.authorization_server, signature_algorithm="HS256"),
    )


@configure
@when(FORM_LOGIN_ENV, PROMPT_ENV, UNLISTED_PROMPT_ENV)
def signing_in_with_a_form(config: SecurityConfig) -> SecurityConfig:
    """Have the end-user sign in with a form, which records when they proved a password.

    The form login reads its fields from the query string too — ``post_only``
    off — the way the tests here send them; a posted form is read either way.
    """
    return replace(
        config,
        providers={
            "users": InMemoryUserProviderConfig(
                users={
                    USER_IDENTIFIER: {"password": USER_PASSWORD, "roles": ["ROLE_USER"]},
                    SECOND_USER_IDENTIFIER: {
                        "password": SECOND_USER_PASSWORD,
                        "roles": ["ROLE_USER"],
                    },
                    SECOND_STEP_USER_IDENTIFIER: {
                        "password": SECOND_STEP_USER_PASSWORD,
                        "roles": ["ROLE_USER"],
                    },
                },
            ),
        },
        # The clear-storage hasher is for tests only: the login checks the
        # password as written above.
        password_hashers={InMemoryUser: PlaintextHasherConfig()},
        firewalls={
            "main": FirewallConfig(
                pattern=r"^/",
                stateless=False,
                provider="users",
                authenticators=(FormLoginConfig(login_path="/login", post_only=False),),
            ),
        },
    )


@configure
@when(FORM_LOGIN_ENV, PROMPT_ENV)
def deciding_the_prompt_at_the_form_login(config: SecurityConfig) -> SecurityConfig:
    """List the prompt step in the form login's firewall, which covers ``/login_check`` too."""
    main = config.firewalls["main"]

    return replace(
        config,
        firewalls={**config.firewalls, "main": replace(main, listeners=(PROMPT_LISTENER,))},
    )


@configure
@when(STATELESS_PROMPT_ENV)
def deciding_the_prompt_without_a_session(config: SecurityConfig) -> SecurityConfig:
    """List the prompt step in the access tokens' firewall, which keeps no session."""
    api = config.firewalls["api"]

    return replace(
        config,
        firewalls={**config.firewalls, "api": replace(api, listeners=(PROMPT_LISTENER,))},
    )


@configure
@when(STATELESS_PROMPT_ENV)
def openid_connect_server_with_the_stateless_login_firewall() -> OpenIdConnectServerConfig:
    """Name the access tokens' firewall as the one end-users sign in again on."""
    return OpenIdConnectServerConfig(login_firewall="api")
