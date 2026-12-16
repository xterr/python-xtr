from __future__ import annotations

from xtr_gotenberg import client


def test_every_exported_name_resolves() -> None:
    assert [name for name in client.__all__ if not hasattr(client, name)] == []


def test_it_exports_the_client_and_its_interface() -> None:
    assert client.__all__ == ["GotenbergClient", "GotenbergClientInterface"]
