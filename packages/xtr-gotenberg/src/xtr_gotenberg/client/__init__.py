"""What sends a builder's request to the Gotenberg server.

A :class:`GotenbergClientInterface` posts the payload a builder collected to a route, and
answers with the response as it starts to arrive.
"""

from __future__ import annotations

from .gotenberg_client_interface import GotenbergClientInterface

__all__ = ["GotenbergClientInterface"]
