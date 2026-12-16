"""The item of ``stages`` a stage turns into."""

from __future__ import annotations

from enum import StrEnum
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Mapping

    from xtr_gotenberg.enumeration import StageOperation
    from xtr_gotenberg.value_object import JsonValue

__all__ = ["stage_json"]


def stage_json(operation: StageOperation, options: Mapping[str, JsonValue]) -> dict[str, JsonValue]:
    """Return the item of ``stages`` running ``operation`` with ``options``.

    An option holding ``None`` is left out, so Gotenberg applies its own default rather than
    one written here; an enumeration member is written as its plain value.

    Args:
        operation: What the stage runs, sent first under ``op``.
        options: Each option under the name Gotenberg reads, holding its JSON value.
    """
    item: dict[str, JsonValue] = {"op": operation.value}
    for name, value in options.items():
        if value is not None:
            item[name] = value.value if isinstance(value, StrEnum) else value
    return item
