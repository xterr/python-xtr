"""The tables a stored deployment keeps its passkeys in, and the mapping.

One driver, built from the table prefix and the class each model is. The
bundle hands it to the ORM integration's mapping pass, which puts the tables
into the definitions of the connection the application picked — so the
application generates its own revision from them, rather than running one
shipped here.

An application owning a model's class mixes that model's mixin —
:class:`CredentialRecordMappingMixin`, :class:`UserEntityMappingMixin` — into
it for the columns, maps it itself, and the driver leaves the shipped table out.
"""

from __future__ import annotations

from .credential_record_mapping_mixin import CredentialRecordMappingMixin
from .driver import Driver
from .mapped_table import mapped_table
from .user_entity_mapping_mixin import UserEntityMappingMixin

__all__ = ["CredentialRecordMappingMixin", "Driver", "UserEntityMappingMixin", "mapped_table"]
