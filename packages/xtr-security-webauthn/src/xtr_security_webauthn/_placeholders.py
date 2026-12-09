"""The user handle no user entity may ever carry."""

from __future__ import annotations

from typing import Final

__all__ = ["PLACEHOLDER_USER_HANDLE"]

PLACEHOLDER_USER_HANDLE: Final = bytes(64)
"""Sixty-four zero bytes: the handle a lookup asks for when it has none to ask for.

A sign-in refused for an id the store lacks still looks up a user handle, so
that it does the same work as one refused for a real id; this is the handle it
looks up. It is longer than every handle the shipped generator makes (32 random
bytes) and refused as the handle of any user entity, so no lookup of it ever
finds one.
"""
