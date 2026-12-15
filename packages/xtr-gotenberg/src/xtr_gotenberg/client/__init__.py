"""What sends a builder's request to the Gotenberg server.

A :class:`GotenbergClientInterface` posts the payload a builder collected to a route, and
answers with the response as it starts to arrive; it also reports the server's health and
version. :class:`GotenbergClient` does so through an HTTP client whose ``base_uri`` is the
server.
"""

from __future__ import annotations

from .gotenberg_client import GotenbergClient
from .gotenberg_client_interface import GotenbergClientInterface

__all__ = ["GotenbergClient", "GotenbergClientInterface"]
