"""Sends every page a policy allowing only the application's own origin, enforced and reported."""

from __future__ import annotations

from xtr_csp.bundle import CspConfig
from xtr_dependency_injection import configure


@configure
def csp() -> CspConfig:
    return CspConfig(enforce={"default-src": ("self",)}, report={"default-src": ("self",)})
