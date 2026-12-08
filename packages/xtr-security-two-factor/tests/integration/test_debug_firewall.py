"""``debug:firewall`` lists the second step in the chain of the firewall that runs it.

The command reads the chain each firewall's context carries, so the step a
firewall's ``two_factor`` authenticator contributes shows where it runs: at
-220, just ahead of the access rules. A firewall without the step lists none.
"""

from __future__ import annotations

import re
from typing import Final

import pytest
from xtr_console import Application, CommandTester
from xtr_dependency_injection.testing import boot_for_test

from tests.support.served import fixture_kernel

pytestmark = pytest.mark.anyio

#: A listener of the chain, by its class name alone.
_ACCESS_LISTENER: Final = re.compile(r"\bAccessListener\b")


async def _listed(firewall_name: str) -> str:
    """Return what ``debug:firewall`` lists of the chain of ``firewall_name``."""
    async with await boot_for_test(fixture_kernel()) as booted:
        application = await booted.container.get(Application)
        tester = CommandTester(application, "debug:firewall")
        exit_code = await tester.execute([firewall_name])

    assert exit_code == 0, tester.display
    return tester.display


async def test_the_step_is_listed_where_it_runs_in_its_firewalls_chain() -> None:
    listed = (await _listed("main")).split("Listeners", 1)[1]

    step = listed.index("TwoFactorAccessListener")
    access = _ACCESS_LISTENER.search(listed)
    assert "-220" in listed
    assert access is not None
    assert step < access.start()


async def test_a_firewall_without_the_step_lists_none() -> None:
    assert "TwoFactorAccessListener" not in await _listed("other")
