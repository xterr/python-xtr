"""The table a model was mapped to, which is where its columns are named."""

from __future__ import annotations

from typing import TYPE_CHECKING, cast

from sqlalchemy.orm import class_mapper

if TYPE_CHECKING:
    from sqlalchemy import Table

__all__ = ["mapped_table"]


def mapped_table(model: type[object], /) -> Table:
    """Return the table ``model`` is mapped to.

    The repositories' contracts are written in models, so a repository names a
    model and the mapping finds the rows. A *condition* — counted only where the
    count is still the one decided on, renamed only under the user's own handle
    — has to name a column instead, and the mapping is the only thing that
    knows which column an attribute became: the shipped table's, or the one an
    application mapped its own class to.

    Raises:
        UnmappedClassError: When ``model`` has not been mapped.
    """
    return cast("Table", class_mapper(model).local_table)
