"""The kernel the fixture builds: the second step's bundle, and the fixture's providers."""

from __future__ import annotations

from xtr_dependency_injection import Kernel

from tests.fixtures.two_factor_firewalls.bundle import FakeProvidersBundle
from tests.fixtures.two_factor_firewalls.config import REAL_FACTORS_ENV, TRUSTED_DEVICE_ENV
from xtr_security_two_factor.bundle import TwoFactorBundle

__all__ = ["kernel"]

kernel = Kernel(
    "tests.fixtures.two_factor_firewalls",
    env="test",
    bundles={
        TwoFactorBundle: {"all": True},
        FakeProvidersBundle: {"all": True, REAL_FACTORS_ENV: False, TRUSTED_DEVICE_ENV: False},
    },
    concurrent_scoped_access=True,
)
