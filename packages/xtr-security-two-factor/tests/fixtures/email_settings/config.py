"""The settings of each environment the fixture is built in.

The default environment sends no code by email; every other one does, kept in
this process, and changes one thing.
"""

from __future__ import annotations

from dataclasses import replace

from xtr_dependency_injection import configure, env, when, when_not
from xtr_security.bundle import (
    FirewallConfig,
    FormLoginConfig,
    InMemoryUserProviderConfig,
    SecurityConfig,
)
from xtr_translation.bundle import TranslationConfig

from xtr_security_two_factor.bundle import (
    EmailConfig,
    EnrollmentConfig,
    InMemoryPersistenceConfig,
    TwoFactorAuthenticatorConfig,
    TwoFactorConfig,
)

from .environments import (
    DIFFERING_CONTEXT_ENV,
    ENROLLMENT_ENV,
    LEAVING_OUT_OTP_ENV,
    OWN_MAILER_ENV,
    SECRET_VARIABLE,
    SENDER,
    SHARED_SECRET_ENV,
    TRANSLATED_ENV,
    UNTHROTTLED_ENV,
)
from .services import OwnAuthCodeMailer

__all__ = [
    "a_firewall_counting_no_code",
    "firewalls_sharing_a_context_deciding_otherwise",
    "naming_methods_that_leave_out_otp",
    "sending_codes_by_email",
    "sending_codes_through_the_applications_mailer",
    "serving_the_enrolment_routes",
    "sharing_the_secret_with_the_encryption_keys",
    "translating_in_memory",
]


@configure
@when_not("test", OWN_MAILER_ENV)
def sending_codes_by_email() -> TwoFactorConfig:
    """Send codes by email from the sender, hashed under the secret the environment holds."""
    return TwoFactorConfig(
        persistence=InMemoryPersistenceConfig(),
        email=EmailConfig(enabled=True, secret=env(SECRET_VARIABLE), sender=SENDER),
    )


@configure
@when(OWN_MAILER_ENV)
def sending_codes_through_the_applications_mailer() -> TwoFactorConfig:
    """Send codes through the application's own mailer, the mailer bundle not listed."""
    return TwoFactorConfig(
        persistence=InMemoryPersistenceConfig(),
        email=EmailConfig(enabled=True, secret=env(SECRET_VARIABLE), mailer=OwnAuthCodeMailer),
    )


@configure
@when(SHARED_SECRET_ENV)
def sharing_the_secret_with_the_encryption_keys(config: TwoFactorConfig) -> TwoFactorConfig:
    """Name the email secret's variable as the encryption key too."""
    return replace(config, encryption_keys=(env(SECRET_VARIABLE),))


@configure
@when(UNTHROTTLED_ENV)
def a_firewall_counting_no_code() -> SecurityConfig:
    """Give a stateful firewall a second step that counts no code submitted."""
    return SecurityConfig(
        providers={"users": InMemoryUserProviderConfig(users={})},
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
@when(DIFFERING_CONTEXT_ENV)
def firewalls_sharing_a_context_deciding_otherwise() -> SecurityConfig:
    """Have two firewalls share one context, their steps holding a sign-in pending for longer."""
    return SecurityConfig(
        providers={"users": InMemoryUserProviderConfig(users={})},
        firewalls={
            "admin": FirewallConfig(
                pattern=r"^/admin",
                stateless=False,
                provider="users",
                context_key="shared",
                authenticators=(
                    FormLoginConfig(login_path="/admin/login", check_path="/admin/login_check"),
                    TwoFactorAuthenticatorConfig(
                        check_path="/admin/2fa_check",
                        auth_form_path="/admin/2fa",
                        pending_lifetime=3600,
                    ),
                ),
            ),
            "main": FirewallConfig(
                pattern=r"^/",
                stateless=False,
                provider="users",
                context_key="shared",
                authenticators=(
                    FormLoginConfig(login_path="/login"),
                    TwoFactorAuthenticatorConfig(),
                ),
            ),
        },
    )


@configure
@when(TRANSLATED_ENV)
def translating_in_memory() -> TranslationConfig:
    """Keep each locale's catalogue in memory: a test writes no cache."""
    return TranslationConfig(cache_dir=None)


@configure
@when(ENROLLMENT_ENV)
def serving_the_enrolment_routes(config: TwoFactorConfig) -> TwoFactorConfig:
    """Serve the enrolment routes, a recent second factor asked of them."""
    return replace(
        config,
        recency_requires_second_factor=True,
        enrollment=EnrollmentConfig(enabled=True),
    )


@configure
@when(LEAVING_OUT_OTP_ENV)
def naming_methods_that_leave_out_otp(config: TwoFactorConfig) -> TwoFactorConfig:
    """Name the methods a second factor is proven by, leaving out the one codes by email record."""
    return replace(config, second_factor_methods=("hwk",))
