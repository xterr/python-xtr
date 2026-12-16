"""Where the live suite finds its Gotenberg server, and the marks every live test module takes.

A live test runs only when both hold: it is asked for with ``-m live`` — a plain ``pytest``
deselects it, as the package's ``addopts`` say — and GOTENBERG_URL names the server.
"""

from __future__ import annotations

import os
from typing import Final

import pytest

__all__ = ["GOTENBERG_URL", "LIVE"]

GOTENBERG_URL: Final = os.environ.get("GOTENBERG_URL", "")
"""The Gotenberg 9.14.0 server the live suite talks to; unset, the suite is skipped."""

LIVE: Final = (
    pytest.mark.live,
    pytest.mark.anyio,
    pytest.mark.skipif(
        not GOTENBERG_URL,
        reason="GOTENBERG_URL is not set: the live suite needs a Gotenberg 9.14.0 server there",
    ),
)
"""A live test module's marks: ``pytestmark = list(LIVE)``."""
