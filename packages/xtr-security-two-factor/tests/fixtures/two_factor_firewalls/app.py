"""The kernel the fixture builds: the security bundle, and the step's factory through its seam."""

from __future__ import annotations

from xtr_dependency_injection import Kernel

from tests.fixtures.two_factor_firewalls.bundle import TwoFactorFirewallsBundle

__all__ = ["kernel"]

kernel = Kernel(
    "tests.fixtures.two_factor_firewalls",
    env="test",
    bundles={TwoFactorFirewallsBundle: {"all": True}},
    concurrent_scoped_access=True,
)
