"""The release of the server is configured, so no request asks it."""

from __future__ import annotations

from xtr_dependency_injection import configure

from xtr_gotenberg.bundle import GotenbergConfig


@configure
def gotenberg() -> GotenbergConfig:
    return GotenbergConfig(version="9.14.0")
