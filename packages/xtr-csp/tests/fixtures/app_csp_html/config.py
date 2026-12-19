"""A strict policy narrowed to HTML responses, and nothing else."""

from __future__ import annotations

from xtr_dependency_injection import configure

from xtr_csp.bundle import CspConfig


@configure
def csp() -> CspConfig:
    return CspConfig(enforce={"default-src": ("self",)}, content_types=("text/html",))
