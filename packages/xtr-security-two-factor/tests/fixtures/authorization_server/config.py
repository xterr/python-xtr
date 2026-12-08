"""The deployment, and the one setting each of its environments changes.

The default environment asks a finished sign-in of the authorization endpoint,
``IS_AUTHENTICATED_FULLY``. ``SIGNED_IN_ONLY_ENV`` asks only for someone
signed in, ``IS_AUTHENTICATED`` — the rule an authorization server alone is
usually given — which a pending sign-in satisfies, and which the second step
holds it back from all the same. ``OPEN_TO_ANYONE_ENV`` opens the endpoint to
anyone, ``PUBLIC_ACCESS``, which lets a pending sign-in reach it: the endpoint
itself refuses it. ``PROMPT_ENV`` is the deployment with the
OpenID Connect provider listed, its prompt step in the login firewall's chain.
``TRUSTED_PROMPT_ENV`` is that deployment letting its users trust a browser.
``HONOURING_PROMPT_ENV`` lets a trusted browser skip the step of a sign-in
asked for afresh too, ``REMEMBERED_PROMPT_ENV`` remembers a browser that asks,
and ``PASSKEY_PROMPT_ENV`` has the first factor state what a passkey checking
its holder proves (``listeners.py``). ``EMAIL_PROMPT_ENV`` is the deployment with
the provider listed, offering codes by email and backup codes through the
step's own routes: an end-user enrols an address and is sent a code there.
"""

from __future__ import annotations

from dataclasses import replace
from typing import Final

from xtr_dependency_injection import configure, when
from xtr_security.bundle import (
    AccessControlConfig,
    FirewallConfig,
    FormLoginConfig,
    InMemoryUserProviderConfig,
    PlaintextHasherConfig,
    RememberMeConfig,
    SecurityConfig,
)
from xtr_security_core import InMemoryUser
from xtr_security_jwt.services.key_loader import generate_signing_key
from xtr_security_oauth2_server.bundle import (
    AuthorizationServerConfig,
    InMemoryPersistenceConfig,
    OAuth2ServerConfig,
    ScopesConfig,
)

from tests.fixtures.two_factor_firewalls.config import PASSWORD
from xtr_security_two_factor.bundle import (
    BackupCodesConfig,
    EmailConfig,
    EnrollmentConfig,
    TrustedDeviceConfig,
    TwoFactorAuthenticatorConfig,
    TwoFactorConfig,
    TwoFactorThrottlingConfig,
)
from xtr_security_two_factor.bundle import (
    InMemoryPersistenceConfig as TwoFactorInMemoryPersistenceConfig,
)

__all__ = [
    "EMAIL_PROMPT_ENV",
    "EMAIL_SENDER",
    "HONOURING_PROMPT_ENV",
    "ISSUER",
    "OPEN_TO_ANYONE_ENV",
    "PASSKEY_PROMPT_ENV",
    "PROMPT_ENV",
    "PROMPT_LISTENER",
    "REMEMBERED_PROMPT_ENV",
    "SIGNED_IN_ONLY_ENV",
    "TRUSTED_PROMPT_ENV",
    "asking_only_for_someone_signed_in",
    "counting_the_codes_and_guarding_the_enrolment",
    "deciding_the_prompt_at_the_login_firewall",
    "honouring_trusted_browsers_afresh",
    "oauth2_server",
    "opening_the_endpoint_to_anyone",
    "remembering_browsers",
    "security",
    "sending_codes_by_email",
    "trusting_browsers",
]

#: Who this server says it is.
ISSUER: Final = "https://testserver"

#: The algorithm the server signs with: a key pair, as an OpenID Connect
#: provider requires.
_ALGORITHM: Final = "ES256"

#: Base64url of the 32 bytes ``00 01 … 1f``: what a code is sealed with.
_ENCRYPTION_KEY: Final = "AAECAwQFBgcICQoLDA0ODxAREhMUFRYXGBkaGxwdHh8="

#: The provider's prompt step, as a firewall's ``listeners`` names it.
PROMPT_LISTENER: Final = "openid_connect_server#prompt_listener"

#: The authorization endpoint asks only for someone signed in.
SIGNED_IN_ONLY_ENV: Final = "signed_in_only"

#: The authorization endpoint is open to anyone.
OPEN_TO_ANYONE_ENV: Final = "open_to_anyone"

#: The OpenID Connect provider decides ``prompt`` at the login firewall.
PROMPT_ENV: Final = "prompt"

#: The OpenID Connect provider decides ``prompt``, and users may trust a browser.
TRUSTED_PROMPT_ENV: Final = "trusted_prompt"

#: As :data:`TRUSTED_PROMPT_ENV`, a trusted browser skipping the step of a
#: sign-in asked for afresh too.
HONOURING_PROMPT_ENV: Final = "honouring_prompt"

#: The OpenID Connect provider decides ``prompt``, and a browser asking to be
#: remembered is.
REMEMBERED_PROMPT_ENV: Final = "remembered_prompt"

#: The OpenID Connect provider decides ``prompt``, and the first factor states
#: what a passkey checking its holder proves.
PASSKEY_PROMPT_ENV: Final = "passkey_prompt"

#: The OpenID Connect provider decides ``prompt``, codes are sent by email, backup codes
#: issued, and both are enrolled through the step's own routes.
EMAIL_PROMPT_ENV: Final = "email_prompt"

#: The address the codes are emailed from.
EMAIL_SENDER: Final = "shop@example.com"

#: Every environment listing the provider's prompt step.
_PROMPT_ENVS: Final = (
    PROMPT_ENV,
    TRUSTED_PROMPT_ENV,
    HONOURING_PROMPT_ENV,
    REMEMBERED_PROMPT_ENV,
    PASSKEY_PROMPT_ENV,
    EMAIL_PROMPT_ENV,
)

#: The key the server signs with, minted once for the test run.
_PRIVATE_KEY: Final = generate_signing_key(_ALGORITHM).as_pem(private=True).decode("utf-8")


@configure
def oauth2_server() -> OAuth2ServerConfig:
    """Describe the server: who it is, what it signs and seals with, and one scope."""
    return OAuth2ServerConfig(
        authorization_server=AuthorizationServerConfig(
            private_key=_PRIVATE_KEY,
            encryption_key=_ENCRYPTION_KEY,
            encryption_key_type="key",
            issuer=ISSUER,
            signature_algorithm=_ALGORITHM,
            enable_device_code_grant=False,
        ),
        scopes=ScopesConfig(available=("read",), default=("read",)),
        persistence=InMemoryPersistenceConfig(),
    )


@configure
def security() -> SecurityConfig:
    """Sign end-users in with a form and a code, in front of the authorization endpoint."""
    return SecurityConfig(
        providers={
            "users": InMemoryUserProviderConfig(
                users={"ada": {"password": PASSWORD, "roles": ["ROLE_USER"]}},
            ),
        },
        # The clear-storage hasher is for tests only.
        password_hashers={InMemoryUser: PlaintextHasherConfig()},
        access_control=(
            AccessControlConfig(path=r"^/login$", attribute="PUBLIC_ACCESS"),
            AccessControlConfig(path=r"^/2fa", attribute="IS_AUTHENTICATED_2FA_IN_PROGRESS"),
            AccessControlConfig(path=r"^/authorize", attribute="IS_AUTHENTICATED_FULLY"),
        ),
        firewalls={
            "main": FirewallConfig(
                pattern=r"^/",
                stateless=False,
                provider="users",
                authenticators=(
                    FormLoginConfig(login_path="/login"),
                    TwoFactorAuthenticatorConfig(throttling=None),
                ),
            ),
        },
    )


@configure
@when(SIGNED_IN_ONLY_ENV)
def asking_only_for_someone_signed_in(config: SecurityConfig) -> SecurityConfig:
    """Ask only for someone signed in at the authorization endpoint."""
    return _with_the_endpoint_asking(config, "IS_AUTHENTICATED")


@configure
@when(OPEN_TO_ANYONE_ENV)
def opening_the_endpoint_to_anyone(config: SecurityConfig) -> SecurityConfig:
    """Open the authorization endpoint to anyone."""
    return _with_the_endpoint_asking(config, "PUBLIC_ACCESS")


def _with_the_endpoint_asking(config: SecurityConfig, attribute: str) -> SecurityConfig:
    """Return ``config`` with the authorization endpoint's rule asking ``attribute``."""
    return replace(
        config,
        access_control=tuple(
            replace(rule, attribute=attribute) if rule.path == r"^/authorize" else rule
            for rule in config.access_control
        ),
    )


@configure
@when(*_PROMPT_ENVS)
def deciding_the_prompt_at_the_login_firewall(config: SecurityConfig) -> SecurityConfig:
    """List the provider's prompt step in the login firewall's chain."""
    main = config.firewalls["main"]
    return replace(
        config,
        firewalls={**config.firewalls, "main": replace(main, listeners=(PROMPT_LISTENER,))},
    )


@configure
@when(REMEMBERED_PROMPT_ENV)
def remembering_browsers(config: SecurityConfig) -> SecurityConfig:
    """Remember a browser that asks, once its sign-in is finished."""
    main = config.firewalls["main"]
    remember_me = RememberMeConfig(secret="fixture-remember-secret")
    return replace(
        config,
        firewalls={
            **config.firewalls,
            "main": replace(main, authenticators=(*main.authenticators, remember_me)),
        },
    )


@configure
@when(TRUSTED_PROMPT_ENV, HONOURING_PROMPT_ENV)
def trusting_browsers() -> TwoFactorConfig:
    """Let users trust a browser, kept in this process."""
    return TwoFactorConfig(
        persistence=TwoFactorInMemoryPersistenceConfig(),
        trusted_device=TrustedDeviceConfig(
            enabled=True,
            secret="fixture-trusted-device-secret-of-32-bytes",
        ),
    )


@configure
@when(HONOURING_PROMPT_ENV)
def honouring_trusted_browsers_afresh(config: TwoFactorConfig) -> TwoFactorConfig:
    """Let a trusted browser skip the step of a sign-in asked for afresh too."""
    return replace(
        config,
        trusted_device=replace(config.trusted_device, honored_on_re_authentication=True),
    )


@configure
@when(EMAIL_PROMPT_ENV)
def sending_codes_by_email() -> TwoFactorConfig:
    """Send codes by email and issue backup codes, enrolled through the step's own routes."""
    return TwoFactorConfig(
        persistence=TwoFactorInMemoryPersistenceConfig(),
        recency_requires_second_factor=True,
        backup_codes=BackupCodesConfig(enabled=True),
        email=EmailConfig(
            enabled=True,
            secret="fixture-email-secret-of-32-bytes!",
            sender=EMAIL_SENDER,
        ),
        enrollment=EnrollmentConfig(enabled=True),
    )


@configure
@when(EMAIL_PROMPT_ENV)
def counting_the_codes_and_guarding_the_enrolment(config: SecurityConfig) -> SecurityConfig:
    """Count the codes the login firewall's step checks, and ask a finished sign-in to enrol."""
    main = config.firewalls["main"]
    authenticators = tuple(
        replace(
            authenticator,
            throttling=TwoFactorThrottlingConfig(secret="fixture-throttling-secret-of-32-bytes"),
        )
        if isinstance(authenticator, TwoFactorAuthenticatorConfig)
        else authenticator
        for authenticator in main.authenticators
    )
    return replace(
        config,
        access_control=(
            AccessControlConfig(path=r"^/account/two-factor", attribute="IS_AUTHENTICATED_FULLY"),
            *config.access_control,
        ),
        firewalls={**config.firewalls, "main": replace(main, authenticators=authenticators)},
    )
