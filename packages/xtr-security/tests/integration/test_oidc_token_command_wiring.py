"""``security:oidc:generate-token``, built over the application's services and run from its console.

Boots the stateful fixture with its login minting the application's own tokens
and the application's clock frozen, then runs the command as the console does:
it is built with every firewall's generator, and mints on the application's
clock — the token's ``iat`` and ``exp``, and a relative not-before counted from
it — never on the system clock beside it.
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Final

import pytest
from joserfc import jwt
from joserfc.jwk import KeySet
from xtr_clock import Clock, MockClock
from xtr_console import Application, CommandTester
from xtr_dependency_injection import Kernel
from xtr_dependency_injection.testing import boot_for_test

from tests.fixtures.stateful_app.config import MINTED_AUDIENCE, MINTED_ISSUER, MINTING_ENV
from tests.fixtures.stateful_app.keys import MINTING_KEY
from xtr_security.bundle import SecurityBundle

pytestmark = pytest.mark.anyio

#: Where the application's clock is frozen: far from the system clock, so a
#: token dated on that one could not pass for one dated on this.
_NOW: Final = datetime(2030, 1, 1, 12, 0, tzinfo=UTC)

#: Wide enough that the token a run prints stays on one line.
_WIDTH: Final = 10_000


async def test_the_token_command_mints_on_the_applications_clock() -> None:
    kernel = Kernel(
        "tests.fixtures.stateful_app",
        env=MINTING_ENV,
        debug=True,
        bundles={SecurityBundle: {"all": True}},
    )

    async with await boot_for_test(
        kernel, env=MINTING_ENV, overrides={Clock: Clock(MockClock(_NOW))}
    ) as booted:
        application = await booted.container.get(Application)
        tester = CommandTester(application, "security:oidc:generate-token", width=_WIDTH)
        exit_code = await tester.execute(["alice", "--ttl=3600", "--not-before=-5 minutes"])

    assert exit_code == 0, tester.error_display
    now = int(_NOW.timestamp())
    assert jwt.decode(tester.display.strip(), KeySet([MINTING_KEY])).claims == {
        "sub": "alice",
        "iat": now,
        "aud": MINTED_AUDIENCE,
        "iss": MINTED_ISSUER,
        "exp": now + 3600,
        "nbf": now - 300,
    }
