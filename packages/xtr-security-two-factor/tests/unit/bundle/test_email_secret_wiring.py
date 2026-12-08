"""Building what the codes sent by email are hashed and counted under."""

from __future__ import annotations

from xtr_security.bundle import FirewallConfig, FormLoginConfig, SecurityConfig

from tests.support.emails import SECRET
from tests.support.wiring import with_security
from xtr_security_two_factor.bundle import (
    EmailConfig,
    TrustedDeviceConfig,
    TwoFactorAuthenticatorConfig,
    TwoFactorThrottlingConfig,
)
from xtr_security_two_factor.bundle._email_secret_wiring import (
    email_code_hasher,
    email_send_limiter,
    throttling_secrets_of,
)
from xtr_security_two_factor.email.email_code_hasher import EmailCodeHasher
from xtr_security_two_factor.email.email_send_limiter import EmailSendLimiter

_THROTTLING_SECRET = "a-throttling-secret-of-32-bytes-at-least"


def test_the_secret_every_firewalls_step_counts_its_codes_under_is_read() -> None:
    security = SecurityConfig(
        firewalls={
            "main": FirewallConfig(
                authenticators=(
                    FormLoginConfig(login_path="/login"),
                    TwoFactorAuthenticatorConfig(
                        throttling=TwoFactorThrottlingConfig(secret=_THROTTLING_SECRET),
                    ),
                ),
            ),
            "api": FirewallConfig(authenticators=(TwoFactorAuthenticatorConfig(throttling=None),)),
        },
    )

    assert throttling_secrets_of(with_security(security)) == (_THROTTLING_SECRET,)


def test_the_hasher_is_built_over_the_email_secret() -> None:
    factory = email_code_hasher(EmailConfig(secret=SECRET), (), TrustedDeviceConfig(), ())

    assert factory.__annotations__["return"] is EmailCodeHasher
    assert isinstance(factory(), EmailCodeHasher)


def test_the_limits_are_built_over_the_applications_storage() -> None:
    factory = email_send_limiter(
        EmailConfig(secret=SECRET),
        (),
        TrustedDeviceConfig(),
        (),
        lock_active=False,
    )

    assert factory.__annotations__["return"] is EmailSendLimiter
    assert "lock_factory" not in factory.__annotations__
