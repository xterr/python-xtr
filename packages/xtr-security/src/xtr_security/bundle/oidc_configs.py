"""The OIDC login configuration: an authorization-code login, described as inert data.

One authenticator ships here — the OIDC authorization-code login — with the
token generator the token-generate command mints through. Both live behind
xtr-security-http's ``oidc`` extra; the bundle registers their factory only
when that extra is installed.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence  # noqa: TC003 -- field types read at runtime
from dataclasses import dataclass, field
from typing import Literal
from urllib.parse import urlsplit

from xtr_dependency_injection.config.env_placeholder import env_placeholders_in
from xtr_security_http.util import is_redirect_target

from xtr_security.exception import InvalidConfigurationError

from .is_configured_redirect_target import is_configured_redirect_target

__all__ = [
    "OidcBackChannelLogoutConfig",
    "OidcEndSessionConfig",
    "OidcLoginConfig",
    "OidcTokenGeneratorConfig",
    "TokenEndpointAuthMethod",
]

TokenEndpointAuthMethod = Literal[
    "none",
    "client_secret_basic",
    "client_secret_post",
    "client_secret_jwt",
    "private_key_jwt",
    "tls_client_auth",
    "self_signed_tls_client_auth",
]
"""How the client authenticates at the provider's token endpoint."""

_KNOWN_METHODS = frozenset(
    (
        "none",
        "client_secret_basic",
        "client_secret_post",
        "client_secret_jwt",
        "private_key_jwt",
        "tls_client_auth",
        "self_signed_tls_client_auth",
    )
)

_METHODS_WITHOUT_SECRET = frozenset(("none", "tls_client_auth", "self_signed_tls_client_auth"))

_KNOWN_PKCE_METHODS = frozenset(("S256", "plain"))

_KNOWN_USER_DATA_SOURCES = frozenset(("userinfo", "id_token"))


def _waits_on_the_environment(value: str) -> bool:
    """Tell whether ``value`` still holds an environment placeholder.

    Its shape cannot be read yet: string methods see the placeholder's token,
    not the path. A configuration a service is built from is checked again once
    the variable is read, against the real value.
    """
    return bool(env_placeholders_in(value))


@dataclass(frozen=True, slots=True)
class OidcTokenGeneratorConfig:
    """The tokens the token-generate command mints for one firewall.

    Attributes:
        algorithms: The signature algorithms a minted token may be signed with.
        keyset: A JWKS document carrying the signing keys.
        audience: The audience a minted token names — one or several.
        issuers: The issuers a minted token may be issued by; exactly one when
            the mint does not name one.
        claim: The claim the user identifier is written to.

    Raises:
        InvalidConfigurationError: When no algorithm, key set, audience or
            issuer is given.
    """

    algorithms: Sequence[str]
    keyset: str
    audience: str | Sequence[str]
    issuers: Sequence[str]
    claim: str = "sub"

    def __post_init__(self) -> None:
        """Check the signing keys, the audience and the issuers are there."""
        if not self.algorithms:
            raise InvalidConfigurationError(
                "An OIDC token generator needs at least one signature algorithm.",
            )
        # Measured and compared, never tested for truth: a value read from the
        # environment is a placeholder until the service needing it is built, and
        # refuses to decide. A length reads a string audience and a sequence alike.
        if self.keyset == "":
            raise InvalidConfigurationError("An OIDC token generator needs its signing keys.")
        if len(self.audience) == 0:
            raise InvalidConfigurationError("An OIDC token generator needs an audience.")
        if not self.issuers:
            raise InvalidConfigurationError(
                "An OIDC token generator needs at least one issuer.",
            )


def _no_authorization_params() -> dict[str, str]:
    """The empty authorization-parameter mapping a login configuration starts with."""
    return {}


@dataclass(frozen=True, slots=True)
class OidcBackChannelLogoutConfig:
    """The back-channel logout a provider pushes its logout tokens to.

    The provider ends one of its sessions and says so out of band — a
    logout token posted to a public route of this application, verified
    against the provider's keys and recorded, so the login it names is
    refused on the browser's next request. The route is the application's
    to map: the bundle registers the handler service, and the application
    serves it at ``route`` — the path it configured here, the same path the
    provider is told to push to.

    Attributes:
        enable: Whether the login takes part in a back-channel logout.
        route: The path the application serves the back-channel route at.
        lifetime: How long an ended session is remembered, in seconds — at
            least as long as a session of this application can stay idle.

    Raises:
        InvalidConfigurationError: When the route is not an absolute path,
            or the lifetime is not positive.
    """

    enable: bool = True
    route: str = "/logout/backchannel"
    lifetime: int = 3600

    def __post_init__(self) -> None:
        """Check the route is a path and the lifetime outlives a session."""
        if not _waits_on_the_environment(self.route) and not self.route.startswith("/"):
            raise InvalidConfigurationError(
                f"The back-channel logout route {self.route!r} is not an absolute "
                "path; route names are not supported, only literal paths.",
            )
        if self.lifetime <= 0:
            raise InvalidConfigurationError(
                "The back-channel logout lifetime must be positive; it has to "
                "outlive the sessions it refuses.",
            )


@dataclass(frozen=True, slots=True)
class OidcEndSessionConfig:
    """The provider's own session ended when the application's logout runs.

    A logout of a login this provider issued redirects to the provider's
    end-session endpoint, so the provider's session of that login ends too
    — the redirect carrying the ID token as its hint and, when one is
    configured, the page to come back to.

    Attributes:
        enable: Whether the logout redirects to the provider.
        post_logout_redirect_path: The path the provider sends the browser
            back to after it ended its session, or ``None`` for the
            provider's own default.

    Raises:
        InvalidConfigurationError: When the redirect path is not an
            absolute path.
    """

    enable: bool = True
    post_logout_redirect_path: str | None = None

    def __post_init__(self) -> None:
        """Check the redirect path is a path."""
        path = self.post_logout_redirect_path
        if path is not None and not _waits_on_the_environment(path) and not path.startswith("/"):
            raise InvalidConfigurationError(
                f"The end-session redirect path {self.post_logout_redirect_path!r} is "
                "not an absolute path; route names are not supported, only literal "
                "paths.",
            )


@dataclass(frozen=True, slots=True)
class OidcLoginConfig:
    """An OIDC authorization-code login: the provider redirects, the callback authenticates.

    The provider is discovered from the ``issuer`` — its endpoints read off the
    well-known document — and the client authenticates at its token endpoint
    by ``token_endpoint_auth_method``. The login answers on ``check_path``.

    Attributes:
        issuer: The provider's issuer URI, the base its discovery document is
            read from.
        client_id: The client the provider knows this application by.
        client_secret: The client's secret, for the secret-bearing endpoint
            authentication methods; ``None`` for the public and TLS ones.
        token_endpoint_auth_method: How the client authenticates at the
            provider's token endpoint.
        scope: The scopes asked of the provider, space-separated; ``openid``
            is always asked beside them.
        check_path: The path the provider redirects the login back to.
        redirect_uri: The absolute URL of ``check_path`` the provider is sent
            as the redirect URI — the one registered for the client — or
            ``None`` to anchor ``check_path`` at the origin each request
            reached. Set it when the request does not carry the public
            origin (behind a proxy terminating TLS) or its ``Host`` is not
            trusted.
        failure_path: The path a callback that fails is redirected to — a
            refusal the provider sent back, or a callback failing the
            login's checks — or ``None`` for the failure handler's default
            login page, ``/login``. Name a page of the application's own
            when it signs in with nothing else.
        pkce_enabled: Whether the login proves its code with a PKCE verifier.
        pkce_method: The PKCE challenge method, ``"S256"`` or ``"plain"``.
        user_data_source: Where the user is read from — the userinfo endpoint
            or the ID token's claims.
        user_identifier_claim: The claim naming the user.
        max_age: The oldest authentication the login accepts, in seconds, or
            ``None`` for no limit.
        authorization_params: Extra query parameters the authorization request
            carries; the login owns the parameters it manages.
        signature_verifier_algorithms: The algorithms the ID token's signature
            is verified against, or ``None`` to read the token without
            verifying its signature.
        client_authentication_keyset: A JWKS document carrying the private
            key the ``private_key_jwt`` method signs its assertion with.
        certificate_options: The certificate the TLS endpoint authentication
            methods present — ``local_cert``, ``local_pk`` and
            ``passphrase`` — carried on the client.
        token_generator: The tokens the token-generate command mints for this
            firewall, or ``None`` when it mints none.
        backchannel_logout: The back-channel logout the provider's logout
            tokens are pushed to, or ``None`` when the login takes part in
            none. Needs a stateful firewall.
        end_session: The provider's own session ended when the
            application's logout runs, or ``None`` for a local logout alone.
        default_target_path: Where a successful callback goes when no page
            was kept for the return trip — a path, or an absolute URL such as
            the origin of a single-page application served apart from the
            login. It is the application's own word, so unlike a kept page it
            may leave the request's origin.
        always_use_default_target_path: Whether a successful callback always
            goes to ``default_target_path``, whatever page was kept.
        success_handler: The application's own success-handler service type,
            answered through the bundle's wrapper — handed the target
            settings and the firewall's name — or ``None`` for the default
            redirect to the kept page or ``default_target_path``.
        failure_handler: The application's own failure-handler service type,
            answered through the bundle's wrapper — handed the failure path —
            or ``None`` for the default redirect to ``failure_path``.

    Raises:
        InvalidConfigurationError: When the issuer or client is missing, when
            a secret-bearing method has no secret or a public one does, or
            when the PKCE method or the user-data source is unknown, the
            redirect URI is no absolute URL of ``check_path``, the failure
            path is no path of the application's own, or the default target
            is empty or neither a path nor an absolute ``http(s)`` URL.
    """

    issuer: str
    client_id: str
    client_secret: str | None = None
    token_endpoint_auth_method: TokenEndpointAuthMethod = "client_secret_basic"  # noqa: S105 -- a method name, not a secret
    scope: str = "openid"
    check_path: str = "/oidc/callback"
    redirect_uri: str | None = None
    failure_path: str | None = None
    pkce_enabled: bool = True
    pkce_method: str = "S256"
    user_data_source: str = "userinfo"
    user_identifier_claim: str = "sub"
    max_age: int | None = None
    authorization_params: Mapping[str, str] = field(default_factory=_no_authorization_params)
    signature_verifier_algorithms: Sequence[str] | None = None
    client_authentication_keyset: str | None = None
    certificate_options: Mapping[str, str] | None = None
    token_generator: OidcTokenGeneratorConfig | None = None
    backchannel_logout: OidcBackChannelLogoutConfig | None = None
    end_session: OidcEndSessionConfig | None = None
    default_target_path: str = "/"
    always_use_default_target_path: bool = False
    success_handler: type | None = None
    failure_handler: type | None = None

    def __post_init__(self) -> None:
        """Check the client, its secret and the login's choices."""
        # Compared, never tested for truth: a value read from the environment is a
        # placeholder until the service needing it is built, and refuses to decide.
        if self.issuer == "":
            raise InvalidConfigurationError("An OIDC login needs the provider's issuer.")
        if self.client_id == "":
            raise InvalidConfigurationError("An OIDC login needs its client id.")
        if self.token_endpoint_auth_method not in _KNOWN_METHODS:
            raise InvalidConfigurationError(
                f"Unknown token endpoint authentication method "
                f"{self.token_endpoint_auth_method!r}; known are {sorted(_KNOWN_METHODS)}.",
            )
        if self.token_endpoint_auth_method in _METHODS_WITHOUT_SECRET:
            if self.client_secret is not None:
                raise InvalidConfigurationError(
                    f"The token endpoint authentication method "
                    f"{self.token_endpoint_auth_method!r} sends no client secret; "
                    f"set client_secret only with a secret-bearing method.",
                )
        elif self.client_secret is None:
            raise InvalidConfigurationError(
                f"The token endpoint authentication method "
                f"{self.token_endpoint_auth_method!r} needs the client secret.",
            )
        if self.token_endpoint_auth_method == "private_key_jwt" and (  # noqa: S105 -- a method name
            self.client_authentication_keyset is None
        ):
            raise InvalidConfigurationError(
                "The private_key_jwt token endpoint authentication method needs its "
                "signing key; set client_authentication_keyset.",
            )
        if self.pkce_enabled and self.pkce_method not in _KNOWN_PKCE_METHODS:
            raise InvalidConfigurationError(
                f"Unknown PKCE method {self.pkce_method!r}; "
                f"known are {sorted(_KNOWN_PKCE_METHODS)}.",
            )
        if self.user_data_source not in _KNOWN_USER_DATA_SOURCES:
            raise InvalidConfigurationError(
                f"Unknown user data source {self.user_data_source!r}; "
                f"known are {sorted(_KNOWN_USER_DATA_SOURCES)}.",
            )
        self._check_redirect_uri()
        self._check_targets()

    def _check_redirect_uri(self) -> None:
        """Check the redirect URI is an absolute URL the login answers on.

        The provider matches it against the URLs registered for the client,
        and the callback it sends is matched against ``check_path``: a
        relative one is refused by the first, another path never reaches the
        second.
        """
        uri = self.redirect_uri
        if uri is None or _waits_on_the_environment(uri):
            return
        parsed = urlsplit(uri)
        if parsed.scheme not in {"http", "https"} or parsed.netloc == "":
            raise InvalidConfigurationError(
                f"The OIDC redirect URI {uri!r} is not an absolute URL; the provider "
                "matches it against the URLs registered for the client.",
            )
        if not _waits_on_the_environment(self.check_path) and parsed.path != self.check_path:
            raise InvalidConfigurationError(
                f"The OIDC redirect URI {uri!r} does not name the check_path "
                f"{self.check_path!r} the login answers the callback on.",
            )

    def _check_targets(self) -> None:
        """Refuse a default target no redirect can carry, and a failure path that is no path.

        No routing resolves a name here. The default target may be an absolute
        URL of another origin; the failure path is a path of the application's
        own — a protocol-relative ``//host`` is another host's. A value the
        container has yet to read waits, and is weighed again once read: a
        parameter reference as the container is built, an environment
        placeholder as a request first builds the firewall.
        """
        if self.default_target_path == "":
            raise InvalidConfigurationError(
                'An OIDC login\'s "default_target_path" must not be empty.',
            )
        if not is_configured_redirect_target(self.default_target_path):
            raise InvalidConfigurationError(
                f'An OIDC login\'s "default_target_path" {self.default_target_path!r} is '
                'neither a path opening with one "/" nor an absolute http(s) URL.',
            )
        path = self.failure_path
        # A failure path is the application's own page: an absolute URL, which
        # the shared check lets a default target be, is refused here — once
        # there is a value to read, a placeholder having no shape until then.
        if path is not None and (
            not is_configured_redirect_target(path)
            or (
                not _waits_on_the_environment(path)
                and is_redirect_target(path)
                and not path.startswith("/")
            )
        ):
            raise InvalidConfigurationError(
                f"The OIDC failure path {path!r} is not a path of the application's own: write "
                'one opening with a single "/" — route names and URLs are not supported.',
            )
