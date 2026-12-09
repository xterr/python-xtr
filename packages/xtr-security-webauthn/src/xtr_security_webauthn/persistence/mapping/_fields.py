"""Which column of a table each attribute of a model is kept in.

Read off the one description of the columns, so the attribute a value is kept
in and the column it is kept in cannot drift apart. A shipped table keys its
rows by a column the description leaves out — an application's own class
chooses its key itself — so each mapping adds it here.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Final

from ._tables import CREDENTIAL_RECORD_COLUMNS, USER_ENTITY_COLUMNS

if TYPE_CHECKING:
    from collections.abc import Mapping

    from sqlalchemy import Table

    type Properties = dict[str, object]

__all__ = ["CREDENTIAL_RECORD", "USER_ENTITY", "columns"]

CREDENTIAL_RECORD: Final[Mapping[str, str]] = {
    "_credential_id_digest": "credential_id_digest",
    **{column.attribute: column.name for column in CREDENTIAL_RECORD_COLUMNS},
}
"""Where a credential record's attributes live, in the table this package ships."""

USER_ENTITY: Final[Mapping[str, str]] = {
    "_user_handle": "user_handle",
    **{column.attribute: column.name for column in USER_ENTITY_COLUMNS},
}
"""Where a user entity's attributes live, in the table this package ships."""


def columns(table: Table, fields: Mapping[str, str]) -> Properties:
    """Return which column of ``table`` each attribute named by ``fields`` is."""
    return {attribute: table.c[column] for attribute, column in fields.items()}
