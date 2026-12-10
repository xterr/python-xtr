"""The column types the mapped tables are built from.

Three decorators over the plain types a database already has, each turning one
column into the thing this package deals in: a list of value objects kept
space-separated the way the protocol writes scopes.

They are referenced by the mapping directly, so nothing has to register them
with a connection, and a generated revision renders each as itself.
"""

from __future__ import annotations

from .grant import Grant
from .imploded_array import ImplodedArray
from .redirect_uri import RedirectUri
from .scope import Scope

__all__ = [
    "Grant",
    "ImplodedArray",
    "RedirectUri",
    "Scope",
]
