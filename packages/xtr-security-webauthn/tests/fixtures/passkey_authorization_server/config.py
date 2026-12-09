"""The server, the firewall in front of it, the second step and the passkeys."""

from __future__ import annotations

from typing import Final

from xtr_dependency_injection import configure
from xtr_security.bundle import (
    AccessControlConfig,
    FirewallConfig,
    InMemoryUserProviderConfig,
    SecurityConfig,
)
from xtr_security_jwt.services.key_loader import generate_signing_key
from xtr_security_oauth2_server.bundle import (
    AuthorizationServerConfig,
    OAuth2ServerConfig,
    ScopesConfig,
)
from xtr_security_oauth2_server.bundle import InMemoryPersistenceConfig as ServerInMemory
from xtr_security_openid_connect_server.bundle import PROMPT_LISTENER
from xtr_security_two_factor.bundle import InMemoryPersistenceConfig as SecondFactorsInMemory
from xtr_security_two_factor.bundle import TotpConfig, TwoFactorAuthenticatorConfig, TwoFactorConfig

from tests.support.second_factors import KEY
from xtr_security_webauthn.bundle import InMemoryPersistenceConfig as PasskeysInMemory
from xtr_security_webauthn.bundle import WebauthnAuthenticatorConfig, WebauthnConfig

__all__ = ["ISSUER", "oauth2_server", "security", "two_factor", "webauthn"]

ISSUER: Final = "https://testserver"
"""Who this server says it is."""

_ALGORITHM: Final = "ES256"

_PRIVATE_KEY: Final = generate_signing_key(_ALGORITHM).as_pem(private=True).decode("utf-8")
"""The key the server signs with, minted once for the test run."""


@configure
def oauth2_server() -> OAuth2ServerConfig:
    """Describe the server: who it is, what it signs and seals with, and one scope."""
    return OAuth2ServerConfig(
        authorization_server=AuthorizationServerConfig(
            private_key=_PRIVATE_KEY,
            encryption_key=KEY,
            encryption_key_type="key",
            issuer=ISSUER,
            signature_algorithm=_ALGORITHM,
            enable_device_code_grant=False,
        ),
        scopes=ScopesConfig(available=("read",), default=("read",)),
        persistence=ServerInMemory(),
    )


@configure
def security() -> SecurityConfig:
    """Sign end-users in with a passkey and, where owed, a code, before the endpoint."""
    return SecurityConfig(
        providers={
            "users": InMemoryUserProviderConfig(
                users={"ada": {"password": None, "roles": ["ROLE_USER"]}}
            )
        },
        access_control=(
            AccessControlConfig(path=r"^/2fa", attribute="IS_AUTHENTICATED_2FA_IN_PROGRESS"),
            AccessControlConfig(path=r"^/authorize", attribute="IS_AUTHENTICATED_FULLY"),
        ),
        firewalls={
            "main": FirewallConfig(
                pattern=r"^/",
                stateless=False,
                provider="users",
                authenticators=(
                    WebauthnAuthenticatorConfig(options_throttling=None),
                    TwoFactorAuthenticatorConfig(json=True, throttling=None),
                ),
                listeners=(PROMPT_LISTENER,),
            ),
        },
    )


@configure
def two_factor() -> TwoFactorConfig:
    """Let users hold an authenticator app, kept in this process."""
    return TwoFactorConfig(
        persistence=SecondFactorsInMemory(),
        totp=TotpConfig(enabled=True),
        encryption_keys=(KEY,),
    )


@configure
def webauthn() -> WebauthnConfig:
    """Keep passkeys in this process, for the test relying party."""
    return WebauthnConfig(
        rp_id="testserver",
        persistence=PasskeysInMemory(),
        fake_credentials_secret="a-decoy-secret-long-enough-for-an-hmac-key-0123",
    )
