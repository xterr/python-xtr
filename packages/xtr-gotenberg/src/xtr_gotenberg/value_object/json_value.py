"""The JSON a value object turns into."""

from __future__ import annotations

__all__ = ["JsonValue"]

type JsonValue = str | int | float | bool | list[JsonValue] | dict[str, JsonValue] | None
"""A value :func:`json.dumps` writes as is: what a value object puts in a JSON form field.

Arrays and objects are only ``list`` and ``dict``, the containers the encoder writes, so a value
typed this way always encodes.
"""
