"""Which column of a table each attribute of a model is kept in.

Read off the one description of the columns, so the attribute a value is kept
in and the column it is kept in cannot drift apart. A shipped table finds its
rows by their identifier, which the description leaves out: an application's
own class chooses its key itself.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Final

from ._tables import (
    BACKUP_CODE_COLUMNS,
    EMAIL_AUTH_CODE_COLUMNS,
    EMAIL_CREDENTIAL_COLUMNS,
    TOTP_CREDENTIAL_COLUMNS,
    TRUSTED_DEVICE_COLUMNS,
)

if TYPE_CHECKING:
    from collections.abc import Mapping

    from sqlalchemy import Table

    type Properties = dict[str, object]

__all__ = [
    "BACKUP_CODE",
    "EMAIL_AUTH_CODE",
    "EMAIL_CREDENTIAL",
    "TOTP_CREDENTIAL",
    "TRUSTED_DEVICE",
    "columns",
]

TOTP_CREDENTIAL: Final[Mapping[str, str]] = {
    "_identifier": "identifier",
    **{column.attribute: column.name for column in TOTP_CREDENTIAL_COLUMNS},
}
"""Where an enrolment's attributes live, in the table this package ships."""

BACKUP_CODE: Final[Mapping[str, str]] = {
    "_identifier": "identifier",
    **{column.attribute: column.name for column in BACKUP_CODE_COLUMNS},
}
"""Where a backup code's attributes live, in the table this package ships."""

TRUSTED_DEVICE: Final[Mapping[str, str]] = {
    "_identifier": "identifier",
    **{column.attribute: column.name for column in TRUSTED_DEVICE_COLUMNS},
}
"""Where a trusted browser's attributes live, in the table this package ships."""

EMAIL_CREDENTIAL: Final[Mapping[str, str]] = {
    "_identifier": "identifier",
    **{column.attribute: column.name for column in EMAIL_CREDENTIAL_COLUMNS},
}
"""Where an email address's attributes live, in the table this package ships."""

EMAIL_AUTH_CODE: Final[Mapping[str, str]] = {
    "_identifier": "identifier",
    **{column.attribute: column.name for column in EMAIL_AUTH_CODE_COLUMNS},
}
"""Where an emailed code's attributes live, in the table this package ships."""


def columns(table: Table, fields: Mapping[str, str]) -> Properties:
    """Return which column of ``table`` each attribute named by ``fields`` is."""
    return {attribute: table.c[column] for attribute, column in fields.items()}
