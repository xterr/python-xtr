"""An origin read as the scheme, the host and the port it names."""

from __future__ import annotations

from typing import Final
from urllib.parse import urlsplit

__all__ = ["origin_parts"]

_DEFAULT_PORTS: Final = {"http": 80, "https": 443}


def origin_parts(origin: str) -> tuple[str, str, int] | None:
    """Return ``origin`` as its scheme, host and port, or ``None`` when it is no web origin.

    Origins compare by these three parts: a browser writes an origin with the
    host lowercased and the default port left out, a configuration may write
    either, and both read the same here. Anything with a path beyond ``/``, a
    query, a fragment or credentials is no origin.
    """
    parsed = urlsplit(origin)
    scheme = parsed.scheme.lower()
    default_port = _DEFAULT_PORTS.get(scheme)
    host = parsed.hostname
    if default_port is None or not host or parsed.username is not None:
        return None
    if parsed.path not in {"", "/"} or parsed.query or parsed.fragment:
        return None
    try:
        port = parsed.port
    except ValueError:
        return None
    return scheme, host, port if port is not None else default_port
