"""Every error this library raises.

All of them derive from :class:`JinjaError`, so one ``except`` catches anything
templating can go wrong with, and a narrower one handles a single cause.
"""

from __future__ import annotations

from .jinja_error import JinjaError
from .jinja_runtime_error import JinjaRuntimeError
from .logic_error import LogicError

__all__ = [
    "JinjaError",
    "JinjaRuntimeError",
    "LogicError",
]
