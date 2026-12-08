"""Reading the fields of a pending token's session state, refusing what is not well formed.

A session keeps what it was handed as JSON, and gives back whatever a store
holds — which an attacker who reached the store may have shaped. Each field a
pending token is rebuilt from is read here, and refused, naming it, when it is
missing or of the wrong type.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, cast

from xtr_security_core.exception import InvalidArgumentError

if TYPE_CHECKING:
    from collections.abc import Mapping

__all__ = ["attributes_field", "firewall_field", "names_field", "timestamp_field"]


def firewall_field(state: Mapping[str, object]) -> str:
    """Return the firewall a session state names.

    Raises:
        InvalidArgumentError: When the field is missing, empty or not a string.
    """
    firewall_name = state.get("firewall")
    if not isinstance(firewall_name, str) or firewall_name == "":
        raise InvalidArgumentError('The session state\'s "firewall" must be a non-empty string.')
    return firewall_name


def names_field(state: Mapping[str, object], name: str) -> list[str]:
    """Return the provider names a session state keeps under ``name``.

    Raises:
        InvalidArgumentError: When the field is missing, not a list, or holds
            anything but strings.
    """
    value = state.get(name)
    if not isinstance(value, list):
        raise InvalidArgumentError(
            f'The session state\'s "{name}" must be a list of provider names.',
        )
    items = cast("list[object]", value)
    names = [item for item in items if isinstance(item, str)]
    if len(names) != len(items):
        raise InvalidArgumentError(
            f'The session state\'s "{name}" must be a list of provider names.',
        )
    return names


def timestamp_field(state: Mapping[str, object], name: str) -> int:
    """Return the Unix timestamp a session state keeps under ``name``.

    Raises:
        InvalidArgumentError: When the field is missing or no whole number.
    """
    value = state.get(name)
    if not isinstance(value, int) or isinstance(value, bool):
        raise InvalidArgumentError(
            f'The session state\'s "{name}" must be a whole number of seconds.',
        )
    return value


def attributes_field(state: Mapping[str, object]) -> dict[str, object]:
    """Return the attributes a session state keeps, as a dictionary of their own.

    Raises:
        InvalidArgumentError: When the field is missing, not an object, or
            keyed by anything but strings.
    """
    value = state.get("attributes")
    if not isinstance(value, dict):
        raise InvalidArgumentError('The session state\'s "attributes" must be an object.')
    entries = cast("dict[object, object]", value)
    attributes = {key: item for key, item in entries.items() if isinstance(key, str)}
    if len(attributes) != len(entries):
        raise InvalidArgumentError(
            'The session state\'s "attributes" must be an object keyed by strings.',
        )
    return attributes
