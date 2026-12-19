"""Every error this library raises.

All of them derive from :class:`CspError`, so one ``except`` catches
anything building a policy or writing a security header can go wrong with,
and a narrower one handles a single cause.
"""

from __future__ import annotations

from .csp_error import CspError

__all__ = [
    "CspError",
]
