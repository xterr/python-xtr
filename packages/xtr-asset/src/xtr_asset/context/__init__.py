"""Where the application is served from, which asset URLs depend on.

:class:`RequestContext` reads it off the request being served, and
:class:`NullContext` is told it, for URLs built with no request around.
"""

from __future__ import annotations

from .context_interface import ContextInterface
from .null_context import NullContext
from .request_context import RequestContext

__all__ = [
    "ContextInterface",
    "NullContext",
    "RequestContext",
]
