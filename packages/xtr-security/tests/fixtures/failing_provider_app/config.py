"""One stateless bearer firewall over the user store that is down, and logs a test reads."""

from __future__ import annotations

from xtr_dependency_injection import configure
from xtr_logging import LoggingConfig
from xtr_logging.config import ServiceHandlerConfig

from tests.fixtures.failing_provider_app.services import DownUserProvider, NamingTokenHandler
from xtr_security.bundle import (
    AccessTokenConfig,
    FirewallConfig,
    SecurityConfig,
    ServiceTokenHandlerConfig,
    ServiceUserProviderConfig,
)

__all__ = ["logging_config", "security"]


@configure
def security() -> SecurityConfig:
    """Return the fixture's security configuration."""
    return SecurityConfig(
        providers={"users": ServiceUserProviderConfig(DownUserProvider)},
        firewalls={
            "api": FirewallConfig(
                pattern=r"^/api",
                provider="users",
                authenticators=(
                    AccessTokenConfig(token_handler=ServiceTokenHandlerConfig(NamingTokenHandler)),
                ),
            ),
        },
    )


@configure
def logging_config() -> LoggingConfig:
    """Send every log record to the capture handler."""
    return LoggingConfig(handlers={"capture": ServiceHandlerConfig(id="capture")})
