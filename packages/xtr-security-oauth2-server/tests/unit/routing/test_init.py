"""What ``xtr_security_oauth2_server.routing`` exports."""

from __future__ import annotations

from xtr_http_kernel import routing as kernel_routing

from xtr_security_oauth2_server import routing


def test_every_exported_name_exists() -> None:
    assert all(hasattr(routing, name) for name in routing.__all__)


def test_paths_by_endpoint_is_the_kernels_lookup() -> None:
    assert "paths_by_endpoint" in routing.__all__
    assert routing.paths_by_endpoint is kernel_routing.paths_by_endpoint
