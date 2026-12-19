"""A policy closed to every source: no script and no style may run, signed or not."""

from __future__ import annotations

from xtr_dependency_injection import configure

from xtr_csp.bundle import CspConfig


@configure
def csp() -> CspConfig:
    return CspConfig(enforce={"default-src": ("none",)})
