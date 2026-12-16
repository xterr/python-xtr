"""Gotenberg reached through its scoped client, answered by the mock transport."""

from __future__ import annotations

from xtr_dependency_injection import configure
from xtr_http_client.bundle import HttpClientConfig, ScopedClientConfig


@configure
def http_client() -> HttpClientConfig:
    return HttpClientConfig(
        mock_response_factory=True,
        scoped_clients={"gotenberg": ScopedClientConfig(base_uri="http://gotenberg.test:3000/")},
    )
