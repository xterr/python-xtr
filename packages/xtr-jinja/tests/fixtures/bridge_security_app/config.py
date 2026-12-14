"""The firewalls and the templates of the served fixture.

A stateless ``api`` firewall on ``^/api`` authenticates bearer tokens; a stateful ``main``
firewall on ``^/`` logs in through a form carrying a forgery token, which wires the token
manager templates mint their tokens with.
"""

from __future__ import annotations

from xtr_dependency_injection import configure
from xtr_security.bundle import (
    AccessTokenConfig,
    FirewallConfig,
    FormLoginConfig,
    PlaintextHasherConfig,
    SecurityConfig,
    ServiceTokenHandlerConfig,
    ServiceUserProviderConfig,
)
from xtr_security_core import InMemoryUser

from tests.fixtures.bridge_security_app.services import FixtureTokenHandler, FixtureUserProvider
from xtr_jinja.bundle import JinjaConfig


@configure
def security() -> SecurityConfig:
    return SecurityConfig(
        providers={"users": ServiceUserProviderConfig(FixtureUserProvider)},
        # The clear-storage hasher is for tests only.
        password_hashers={InMemoryUser: PlaintextHasherConfig()},
        firewalls={
            "api": FirewallConfig(
                pattern=r"^/api",
                provider="users",
                authenticators=(
                    AccessTokenConfig(
                        token_handler=ServiceTokenHandlerConfig(FixtureTokenHandler), realm="api"
                    ),
                ),
            ),
            "main": FirewallConfig(
                pattern=r"^/",
                stateless=False,
                provider="users",
                authenticators=(
                    FormLoginConfig(login_path="/login", enable_csrf=True, post_only=False),
                ),
            ),
        },
    )


@configure
def jinja() -> JinjaConfig:
    return JinjaConfig(
        default_path="%kernel.project_dir%/tests/fixtures/bridge_security_app/templates",
        # Nothing is written into the package while its tests run.
        cache=False,
    )
