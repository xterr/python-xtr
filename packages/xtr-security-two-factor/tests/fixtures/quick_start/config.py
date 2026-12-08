"""The quick start's configuration: a firewall with a second step, and the factors it offers."""

from __future__ import annotations

from xtr_dependency_injection import configure, env
from xtr_security.bundle import (
    AccessControlConfig,
    AutoHasherConfig,
    FirewallConfig,
    FormLoginConfig,
    InMemoryUserProviderConfig,
    LogoutConfig,
    SecurityConfig,
)
from xtr_security_core import InMemoryUser

from tests.fixtures.quick_start.users import USERS
from xtr_security_two_factor.bundle import (
    BackupCodesConfig,
    InMemoryPersistenceConfig,
    TotpConfig,
    TrustedDeviceConfig,
    TwoFactorAuthenticatorConfig,
    TwoFactorConfig,
    TwoFactorThrottlingConfig,
)

__all__ = ["security", "two_factor"]


@configure
def security() -> SecurityConfig:
    """Sign users in with a form, then a code, on a firewall keeping a session."""
    return SecurityConfig(
        password_hashers={InMemoryUser: AutoHasherConfig()},
        providers={"users": InMemoryUserProviderConfig(users=USERS)},
        access_control=(
            AccessControlConfig(path=r"^/login$", attribute="PUBLIC_ACCESS"),
            AccessControlConfig(path=r"^/logout$", attribute="PUBLIC_ACCESS"),
            AccessControlConfig(path=r"^/2fa", attribute="IS_AUTHENTICATED_2FA_IN_PROGRESS"),
            AccessControlConfig(path=r"^/", attribute="IS_AUTHENTICATED_FULLY"),
        ),
        firewalls={
            "main": FirewallConfig(
                pattern=r"^/",
                stateless=False,
                provider="users",
                logout=LogoutConfig(),
                authenticators=(
                    FormLoginConfig(login_path="/login", enable_csrf=True),
                    TwoFactorAuthenticatorConfig(
                        enable_csrf=True,
                        throttling=TwoFactorThrottlingConfig(
                            secret=env("TWO_FACTOR_THROTTLING_SECRET"),
                        ),
                    ),
                ),
            ),
        },
    )


@configure
def two_factor() -> TwoFactorConfig:
    """Offer an authenticator app, backup codes and trusted browsers."""
    return TwoFactorConfig(
        persistence=InMemoryPersistenceConfig(),
        totp=TotpConfig(enabled=True, issuer="Shop"),
        backup_codes=BackupCodesConfig(enabled=True),
        trusted_device=TrustedDeviceConfig(
            enabled=True,
            secret=env("TWO_FACTOR_TRUSTED_DEVICE_SECRET"),
        ),
        encryption_keys=(env("TWO_FACTOR_ENCRYPTION_KEY"),),
    )
