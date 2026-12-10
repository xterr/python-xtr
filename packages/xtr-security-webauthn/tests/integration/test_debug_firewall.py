"""``debug:firewall`` names the passkey sign-in of the firewall that runs it.

The passkey authenticator answers the firewall's unauthenticated requests — the
entry point — and the options listener runs in its chain at priority 0.
"""

from __future__ import annotations

import re

import pytest
from xtr_console import Application, CommandTester
from xtr_dependency_injection import Kernel
from xtr_dependency_injection.testing import boot_for_test

from tests.support.served_passkeys import PASSKEY_APP
from xtr_security_webauthn.bundle import WebauthnBundle

pytestmark = pytest.mark.anyio


async def test_the_passkey_sign_in_is_listed_in_its_firewall() -> None:
    kernel = Kernel(PASSKEY_APP, env="test", debug=True, bundles={WebauthnBundle: {"all": True}})
    async with await boot_for_test(kernel) as booted:
        application = await booted.container.get(Application)
        tester = CommandTester(application, "debug:firewall")
        exit_code = await tester.execute(["main"])

    assert exit_code == 0, tester.display
    assert "Entry point: FallbackWebauthnAuthenticator" in tester.display
    listeners = tester.display.split("Listeners", 1)[1]
    listed = next(line for line in listeners.splitlines() if "AssertionOptionsListener" in line)
    cells = [cell.strip() for cell in re.split(r"[│|]", listed) if cell.strip()]
    assert cells == ["AssertionOptionsListener", "0"]
