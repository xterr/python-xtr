"""A stateless JSON login over one in-memory user, translated by the request's locale."""

from __future__ import annotations

from pathlib import Path

from xtr_dependency_injection import configure
from xtr_http_kernel.bundle import HttpKernelConfig
from xtr_security_core import InMemoryUser
from xtr_translation.bundle import TranslationConfig

from xtr_security.bundle import (
    InMemoryUserProviderConfig,
    JsonLoginConfig,
    PlaintextHasherConfig,
    SecurityConfig,
)
from xtr_security.firewall_config import FirewallConfig

__all__ = ["http_kernel", "security", "translation"]


@configure
def http_kernel() -> HttpKernelConfig:
    """Negotiate English, French or German from the request's header."""
    return HttpKernelConfig(
        default_locale="en",
        enabled_locales=("en", "fr", "de"),
        set_locale_from_accept_language=True,
    )


@configure
def translation() -> TranslationConfig:
    """Read the application's own translations last, in memory."""
    return TranslationConfig(
        default_path=str(Path(__file__).parent / "translations"), cache_dir=None
    )


@configure
def security() -> SecurityConfig:
    """Log ``ada`` in with a JSON document posted to ``/api/login``."""
    return SecurityConfig(
        providers={
            "users": InMemoryUserProviderConfig(
                users={"ada": {"password": "secret", "roles": ["ROLE_USER"], "enabled": True}}
            )
        },
        # The clear-storage hasher is for tests only.
        password_hashers={InMemoryUser: PlaintextHasherConfig()},
        firewalls={
            "api": FirewallConfig(
                pattern=r"^/api",
                stateless=True,
                provider="users",
                authenticators=(JsonLoginConfig(check_path="/api/login"),),
            ),
        },
    )
