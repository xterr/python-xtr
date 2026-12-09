"""The column types the mapped tables keep their values in.

Decorators over the plain types a database already has: a passkey's transports
and an attestation's certificates written as text. Referenced by the mapping
directly, so nothing has to register them with a connection, and a generated
revision renders each as itself.
"""

from __future__ import annotations

from .transports import Transports
from .trust_path import TrustPath

__all__ = ["Transports", "TrustPath"]
