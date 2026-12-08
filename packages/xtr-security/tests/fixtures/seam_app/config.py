"""The security configuration the seam fixture is built from.

An ``api`` firewall whose authenticators are the fake ``fake_oauth2`` one — an
instance of a config type the family never declared — and the fake second step,
which adds a listener of its own to the firewall's chain, beside the step the
application lists there itself; an access-control rule gates a route by a scope
the fake handler grants. An ``other`` firewall runs the fake authenticator
alone, so its chain carries no second step.
"""

from __future__ import annotations

from xtr_dependency_injection import configure
from xtr_security_http import oauth2_scope

from tests.fixtures.seam_app.factories import FakeOAuth2Config, FakeTwoStepConfig
from tests.fixtures.seam_app.listeners import APPLICATION_STEP
from xtr_security.bundle import AccessControlConfig, FirewallConfig, SecurityConfig

__all__ = ["security"]


@configure
def security() -> SecurityConfig:
    """Return the seam fixture's security configuration."""
    return SecurityConfig(
        firewalls={
            "api": FirewallConfig(
                pattern=r"^/api",
                authenticators=(
                    FakeOAuth2Config(realm="fake"),
                    FakeTwoStepConfig(marker="api:two-step"),
                ),
                listeners=(APPLICATION_STEP,),
            ),
            "other": FirewallConfig(
                pattern=r"^/other",
                authenticators=(FakeOAuth2Config(realm="other"),),
            ),
        },
        access_control=(
            AccessControlConfig(path=r"^/api/scoped", attribute=oauth2_scope("fake:read")),
            AccessControlConfig(path=r"^/api", attribute="IS_AUTHENTICATED"),
            AccessControlConfig(path=r"^/other", attribute="IS_AUTHENTICATED"),
        ),
    )
