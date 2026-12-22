"""The security configuration of the fixture, and the one setting each environment changes.

``main`` signs users in with a form — remembered when they ask, counted by the
login throttling — and asks those who enrolled for a code; ``other`` signs them
in with a form alone. Both keep a session. The access rules open the login
pages, the logout and the public pages to anyone, the second step's own paths
to a pending sign-in, and every other path to a finished sign-in alone — but
for the pages under ``/signed-in``, open to anyone signed in.

Each environment other than the default changes one thing, so a test serves
exactly the deployment it is about. Every one but :data:`REAL_FACTORS_ENV` and
:data:`TRUSTED_DEVICE_ENV` asks for the fixture's own providers; those offer the
package's, users enrolling in them as they would in an application — and the
second lets users trust a browser too.
"""

from __future__ import annotations

from dataclasses import replace
from typing import TYPE_CHECKING, Final

from xtr_dependency_injection import configure, when
from xtr_security.bundle import (
    AccessControlConfig,
    FirewallConfig,
    FormLoginConfig,
    InMemoryUserProviderConfig,
    JsonLoginConfig,
    LoginThrottlingConfig,
    LogoutConfig,
    PlaintextHasherConfig,
    RememberMeConfig,
    SecurityConfig,
)
from xtr_security_core import InMemoryUser

from tests.support.encryption import KEY
from xtr_security_two_factor.bundle import (
    BackupCodesConfig,
    EmailConfig,
    EnrollmentConfig,
    InMemoryPersistenceConfig,
    TotpConfig,
    TrustedDeviceConfig,
    TwoFactorAuthenticatorConfig,
    TwoFactorConfig,
    TwoFactorThrottlingConfig,
)

from .services import ScopedRequiredHandler

if TYPE_CHECKING:
    from collections.abc import Mapping

__all__ = [
    "CODE_LIMIT",
    "CSRF_ENV",
    "EMAIL_CODE_LIFETIME",
    "EMAIL_CSRF_ENV",
    "EMAIL_ENV",
    "EMAIL_SENDER",
    "EMAIL_WITHOUT_RESEND_ENV",
    "ENROLLMENT_ENV",
    "ENROLLMENT_KEY_HELD_ENV",
    "ENROLLMENT_MULTI_FACTOR_ENV",
    "ENROLLMENT_OWN_GUARD_ENV",
    "ENROLLMENT_PAGE",
    "ENROLLMENT_WHITELISTED_ENV",
    "JSON_BACKUP_CODES_ENV",
    "JSON_ENV",
    "MULTI_FACTOR_ENV",
    "PASSWORD",
    "PENDING_LIFETIME",
    "PREPARE_ON_ACCESS_DENIED_ENV",
    "PREPARE_ON_LOGIN_ENV",
    "REAL_FACTORS_ENV",
    "SCOPED_REQUIRED_HANDLER_ENV",
    "SHARED_CONTEXT_ENV",
    "SHARED_CONTEXT_ONE_FACTOR_ENV",
    "TOTP_ISSUER",
    "TRUSTED_DEVICE_ENV",
    "TRUSTED_DEVICE_WITHOUT_SECRET_ENV",
    "USERS",
    "answering_through_a_handler_of_each_request",
    "carrying_forgery_tokens",
    "counting_more_codes",
    "offering_backup_codes",
    "offering_email",
    "offering_enrolment",
    "offering_real_factors",
    "preparing_on_access_denied",
    "preparing_on_login",
    "proving_every_factor",
    "security",
    "sharing_one_context",
    "signing_in_over_json",
    "skipping_the_step_from_the_test_client",
    "trusting_browsers",
    "trusting_browsers_without_a_secret",
]

#: Every user's password.
PASSWORD: Final = "secret"

#: The users, by identifier: ``ada`` enrolled in a second factor, ``eve`` in none.
USERS: Final[Mapping[str, Mapping[str, object]]] = {
    "ada": {"password": PASSWORD, "roles": ["ROLE_USER"]},
    "eve": {"password": PASSWORD, "roles": ["ROLE_USER"]},
}

#: How many codes an account may submit in a window.
CODE_LIMIT: Final = 3

#: How many seconds a pending sign-in lasts.
PENDING_LIFETIME: Final = 600

#: How the codes of every firewall running the step on the main context are counted.
_THROTTLING: Final = TwoFactorThrottlingConfig(
    secret="fixture-throttling-secret-of-32-bytes",
    limit=CODE_LIMIT,
)

#: The second step proves every factor the user enrolled.
MULTI_FACTOR_ENV: Final = "multi_factor"

#: The provider asked for first is prepared as the first factor succeeds.
PREPARE_ON_LOGIN_ENV: Final = "prepare_on_login"

#: The provider asked for now is prepared as a pending sign-in is sent to the form.
PREPARE_ON_ACCESS_DENIED_ENV: Final = "prepare_on_access_denied"

#: The login form and the code form both carry a forgery token.
CSRF_ENV: Final = "csrf"

#: The second step of ``main`` answers through a required handler of each request.
SCOPED_REQUIRED_HANDLER_ENV: Final = "scoped_required_handler"

#: A firewall of its own signs a client speaking JSON in, its second step in JSON too.
JSON_ENV: Final = "json"

#: The JSON firewall of :data:`JSON_ENV`, beside the fixture's providers, with backup codes too.
JSON_BACKUP_CODES_ENV: Final = "json_backup_codes"

#: The package's own factors are offered, kept in this process; no fixture provider is.
REAL_FACTORS_ENV: Final = "real_factors"

#: The package's own factors are offered, and users may trust a browser to skip the step.
TRUSTED_DEVICE_ENV: Final = "trusted_device"

#: As :data:`TRUSTED_DEVICE_ENV`, the deployment having left the trust secret empty.
TRUSTED_DEVICE_WITHOUT_SECRET_ENV: Final = "trusted_device_without_secret"

#: ``other`` runs the second step too, in the security context of ``main``.
SHARED_CONTEXT_ENV: Final = "shared_context"

#: As :data:`SHARED_CONTEXT_ENV`, ``main`` proving every factor and ``other`` any one: refused.
SHARED_CONTEXT_ONE_FACTOR_ENV: Final = "shared_context_one_factor"

#: The application's name, as an authenticator app shows it.
TOTP_ISSUER: Final = "Fixture Shop"

#: Codes are sent by email, kept in this process, through the mailer bundle; no fixture
#: provider is offered.
EMAIL_ENV: Final = "email"

#: The address the codes are emailed from.
EMAIL_SENDER: Final = "shop@example.com"

#: How many seconds an emailed code lasts there: less than a pending sign-in.
EMAIL_CODE_LIFETIME: Final = 120

#: As :data:`EMAIL_ENV`, the login form and the code form carrying a forgery token.
EMAIL_CSRF_ENV: Final = "email_csrf"

#: As :data:`EMAIL_ENV`, the routes file leaving the route sending a code again out.
EMAIL_WITHOUT_RESEND_ENV: Final = "email_without_resend"

#: The step's own enrolment routes serve, every factor is offered — an app, backup codes,
#: codes by email — users may trust a browser, and both forms carry a forgery token.
ENROLLMENT_ENV: Final = "enrollment"

#: As :data:`ENROLLMENT_ENV`, a sign-in from the test client's address skipping its step.
ENROLLMENT_WHITELISTED_ENV: Final = "enrollment_whitelisted"

#: As :data:`ENROLLMENT_ENV`, the password's passport stating what a passkey checking its holder
#: proves instead: a key held, the holder present, several factors at once.
ENROLLMENT_MULTI_FACTOR_ENV: Final = "enrollment_multi_factor"

#: As :data:`ENROLLMENT_WHITELISTED_ENV`, the password's passport stating what a passkey its holder
#: only touched proves instead: a key held and the holder present, no more.
ENROLLMENT_KEY_HELD_ENV: Final = "enrollment_key_held"

#: As :data:`ENROLLMENT_ENV`, a bundle of the application's own registering the guard every
#: change of factors is weighed by: one asking every sign-in for a second factor.
ENROLLMENT_OWN_GUARD_ENV: Final = "enrollment_own_guard"

#: Where the application renders its enrolment page in those environments: the default
#: ``enrollment.page``, beside the step's own routes.
ENROLLMENT_PAGE: Final = "/account/two-factor"


@configure
def security() -> SecurityConfig:
    """Return the fixture's security configuration."""
    return SecurityConfig(
        providers={"users": InMemoryUserProviderConfig(users=dict(USERS))},
        # The clear-storage hasher is for tests only.
        password_hashers={InMemoryUser: PlaintextHasherConfig()},
        access_control=(
            AccessControlConfig(path=r"^/login$", attribute="PUBLIC_ACCESS"),
            AccessControlConfig(path=r"^/other/login$", attribute="PUBLIC_ACCESS"),
            AccessControlConfig(path=r"^/logout$", attribute="PUBLIC_ACCESS"),
            AccessControlConfig(path=r"^/public", attribute="PUBLIC_ACCESS"),
            AccessControlConfig(path=r"^/2fa", attribute="IS_AUTHENTICATED_2FA_IN_PROGRESS"),
            AccessControlConfig(path=r"^/signed-in", attribute="IS_AUTHENTICATED"),
            AccessControlConfig(path=r"^/", attribute="IS_AUTHENTICATED_FULLY"),
        ),
        firewalls={
            "other": FirewallConfig(
                pattern=r"^/other",
                stateless=False,
                provider="users",
                authenticators=(
                    FormLoginConfig(login_path="/other/login", check_path="/other/login_check"),
                ),
            ),
            "main": FirewallConfig(
                pattern=r"^/",
                stateless=False,
                provider="users",
                logout=LogoutConfig(enable_csrf=False),
                login_throttling=LoginThrottlingConfig(
                    secret="fixture-login-secret",
                    global_limit=50,
                    local_limit=50,
                ),
                authenticators=(
                    FormLoginConfig(login_path="/login"),
                    RememberMeConfig(secret="fixture-remember-secret"),
                    TwoFactorAuthenticatorConfig(
                        pending_lifetime=PENDING_LIFETIME,
                        throttling=_THROTTLING,
                    ),
                ),
            ),
        },
    )


def _with_main(config: SecurityConfig, **changes: object) -> SecurityConfig:
    """Return ``config`` with the second step of ``main`` changed as ``changes`` say."""
    main = config.firewalls["main"]
    authenticators = tuple(
        replace(authenticator, **changes)
        if isinstance(authenticator, TwoFactorAuthenticatorConfig)
        else authenticator
        for authenticator in main.authenticators
    )
    return replace(
        config,
        firewalls={**config.firewalls, "main": replace(main, authenticators=authenticators)},
    )


@configure
@when(MULTI_FACTOR_ENV, SHARED_CONTEXT_ONE_FACTOR_ENV)
def proving_every_factor(config: SecurityConfig) -> SecurityConfig:
    """Ask a user for every factor they enrolled."""
    return _with_main(config, multi_factor=True)


@configure
@when(PREPARE_ON_LOGIN_ENV)
def preparing_on_login(config: SecurityConfig) -> SecurityConfig:
    """Prepare the provider asked for first as the first factor succeeds."""
    return _with_main(config, prepare_on_login=True)


@configure
@when(PREPARE_ON_ACCESS_DENIED_ENV)
def preparing_on_access_denied(config: SecurityConfig) -> SecurityConfig:
    """Prepare the provider asked for now as a pending sign-in is sent to the form."""
    return _with_main(config, prepare_on_access_denied=True)


@configure
@when(SCOPED_REQUIRED_HANDLER_ENV)
def answering_through_a_handler_of_each_request(config: SecurityConfig) -> SecurityConfig:
    """Answer a pending sign-in owing a code through the fixture's scoped handler."""
    return _with_main(config, authentication_required_handler=ScopedRequiredHandler)


@configure
@when(
    CSRF_ENV,
    EMAIL_CSRF_ENV,
    ENROLLMENT_ENV,
    ENROLLMENT_WHITELISTED_ENV,
    ENROLLMENT_MULTI_FACTOR_ENV,
    ENROLLMENT_KEY_HELD_ENV,
    ENROLLMENT_OWN_GUARD_ENV,
)
def carrying_forgery_tokens(config: SecurityConfig) -> SecurityConfig:
    """Have the login form and the code form carry a forgery token."""
    changed = _with_main(config, enable_csrf=True)
    main = changed.firewalls["main"]
    authenticators = tuple(
        replace(authenticator, enable_csrf=True)
        if isinstance(authenticator, FormLoginConfig)
        else authenticator
        for authenticator in main.authenticators
    )
    return replace(
        changed,
        firewalls={**changed.firewalls, "main": replace(main, authenticators=authenticators)},
    )


@configure
@when(JSON_ENV, JSON_BACKUP_CODES_ENV)
def signing_in_over_json(config: SecurityConfig) -> SecurityConfig:
    """Put a firewall of its own in front of ``/api``, signing a client speaking JSON in.

    The JSON login and the second step both leave the challenge of a request
    nothing authenticated to another, so the firewall names its entry point.
    """
    api = FirewallConfig(
        pattern=r"^/api",
        stateless=False,
        provider="users",
        entry_point="api",
        authenticators=(
            JsonLoginConfig(check_path="/api/login"),
            TwoFactorAuthenticatorConfig(
                json=True,
                check_path="/api/2fa_check",
                auth_form_path="/api/2fa",
                throttling=TwoFactorThrottlingConfig(
                    secret="fixture-throttling-secret-of-32-bytes",
                ),
            ),
        ),
    )
    return replace(
        config,
        access_control=(
            AccessControlConfig(path=r"^/api/login$", attribute="PUBLIC_ACCESS"),
            AccessControlConfig(path=r"^/api/2fa", attribute="IS_AUTHENTICATED_2FA_IN_PROGRESS"),
            *config.access_control,
        ),
        firewalls={"api": api, **config.firewalls},
    )


@configure
@when(SHARED_CONTEXT_ENV, SHARED_CONTEXT_ONE_FACTOR_ENV)
def sharing_one_context(config: SecurityConfig) -> SecurityConfig:
    """Have ``other`` read the security context of ``main``, running a second step of its own.

    A sign-in begun on either firewall is the other's too; the pages under
    ``/other/signed-in`` are open to anyone signed in, as those under
    ``/signed-in`` are. The step of ``other`` counts codes as the one of
    ``main`` does — one count, under one secret and limit — and decides as
    it does by default.
    """
    other = replace(
        config.firewalls["other"],
        context_key="main",
        authenticators=(
            FormLoginConfig(login_path="/other/login", check_path="/other/login_check"),
            TwoFactorAuthenticatorConfig(
                check_path="/other/2fa_check",
                auth_form_path="/other/2fa",
                throttling=_THROTTLING,
            ),
        ),
    )
    return replace(
        config,
        access_control=(
            AccessControlConfig(path=r"^/other/2fa", attribute="IS_AUTHENTICATED_2FA_IN_PROGRESS"),
            AccessControlConfig(path=r"^/other/signed-in", attribute="IS_AUTHENTICATED"),
            *config.access_control,
        ),
        firewalls={**config.firewalls, "other": other},
    )


@configure
@when(REAL_FACTORS_ENV, TRUSTED_DEVICE_ENV, TRUSTED_DEVICE_WITHOUT_SECRET_ENV)
def offering_real_factors() -> TwoFactorConfig:
    """Offer an authenticator app and backup codes, kept in this process, under the test key."""
    return TwoFactorConfig(
        persistence=InMemoryPersistenceConfig(),
        totp=TotpConfig(enabled=True, issuer=TOTP_ISSUER),
        backup_codes=BackupCodesConfig(enabled=True),
        encryption_keys=(KEY,),
    )


@configure
@when(JSON_BACKUP_CODES_ENV)
def offering_backup_codes() -> TwoFactorConfig:
    """Offer backup codes beside the fixture's providers, kept in this process."""
    return TwoFactorConfig(
        persistence=InMemoryPersistenceConfig(),
        backup_codes=BackupCodesConfig(enabled=True),
    )


@configure
@when(EMAIL_ENV, EMAIL_CSRF_ENV, EMAIL_WITHOUT_RESEND_ENV)
def offering_email() -> TwoFactorConfig:
    """Send codes by email, kept in this process, each lasting :data:`EMAIL_CODE_LIFETIME`."""
    return TwoFactorConfig(
        persistence=InMemoryPersistenceConfig(),
        email=EmailConfig(
            enabled=True,
            secret="fixture-email-secret-of-32-bytes!",
            sender=EMAIL_SENDER,
            lifetime=EMAIL_CODE_LIFETIME,
        ),
    )


@configure
@when(
    EMAIL_ENV,
    EMAIL_CSRF_ENV,
    EMAIL_WITHOUT_RESEND_ENV,
    ENROLLMENT_ENV,
    ENROLLMENT_WHITELISTED_ENV,
    ENROLLMENT_MULTI_FACTOR_ENV,
    ENROLLMENT_KEY_HELD_ENV,
    ENROLLMENT_OWN_GUARD_ENV,
)
def counting_more_codes(config: SecurityConfig) -> SecurityConfig:
    """Let an account submit enough codes for an emailed one to be spent by its wrong tries."""
    return _with_main(
        config,
        throttling=TwoFactorThrottlingConfig(
            secret="fixture-throttling-secret-of-32-bytes",
            limit=20,
        ),
    )


@configure
@when(TRUSTED_DEVICE_ENV)
def trusting_browsers(config: TwoFactorConfig) -> TwoFactorConfig:
    """Let users trust a browser, bound to their password as well as their factors."""
    return replace(
        config,
        trusted_device=TrustedDeviceConfig(
            enabled=True,
            secret="fixture-trusted-device-secret-of-32-bytes",
            signature_properties=("password",),
        ),
    )


@configure
@when(TRUSTED_DEVICE_WITHOUT_SECRET_ENV)
def trusting_browsers_without_a_secret(config: TwoFactorConfig) -> TwoFactorConfig:
    """Let users trust a browser, with the secret left empty, as the recipe writes it."""
    return replace(config, trusted_device=TrustedDeviceConfig(enabled=True, secret=""))


@configure
@when(
    ENROLLMENT_ENV,
    ENROLLMENT_WHITELISTED_ENV,
    ENROLLMENT_MULTI_FACTOR_ENV,
    ENROLLMENT_KEY_HELD_ENV,
    ENROLLMENT_OWN_GUARD_ENV,
)
def offering_enrolment() -> TwoFactorConfig:
    """Serve the enrolment routes, every factor offered, a recent second factor asked of them."""
    return TwoFactorConfig(
        persistence=InMemoryPersistenceConfig(),
        recency_requires_second_factor=True,
        totp=TotpConfig(enabled=True, issuer=TOTP_ISSUER),
        backup_codes=BackupCodesConfig(enabled=True),
        email=EmailConfig(
            enabled=True,
            secret="fixture-email-secret-of-32-bytes!",
            sender=EMAIL_SENDER,
            lifetime=EMAIL_CODE_LIFETIME,
        ),
        trusted_device=TrustedDeviceConfig(
            enabled=True,
            secret="fixture-trusted-device-secret-of-32-bytes",
        ),
        enrollment=EnrollmentConfig(enabled=True),
        encryption_keys=(KEY,),
    )


@configure
@when(ENROLLMENT_WHITELISTED_ENV, ENROLLMENT_KEY_HELD_ENV)
def skipping_the_step_from_the_test_client(config: TwoFactorConfig) -> TwoFactorConfig:
    """Let a sign-in from the address the test client connects from skip its second step."""
    return replace(config, ip_whitelist=("127.0.0.1",))
