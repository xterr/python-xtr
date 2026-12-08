"""Reading the allow list as the networks it names, and refusing an entry that names none.

An entry of the allow list is an address — ``192.0.2.7``, ``2001:db8::7`` — or a
network in CIDR notation — ``10.0.0.0/8``, ``2001:db8::/32`` — read as the
condition weighing it reads it. Anything else would hold no address, silently:
a typing mistake, a prefix longer than the address, a zone (``fe80::1%eth0``)
naming an interface of whichever host reads it, or several entries written as
one, separated by commas, as an environment variable tends to hold them. So
such an entry is refused, named, before the step relies on the list.
"""

from __future__ import annotations

from ipaddress import IPv4Address, IPv6Address
from typing import TYPE_CHECKING, Final

from xtr_security_two_factor.exception.invalid_configuration_error import (
    InvalidConfigurationError,
)

if TYPE_CHECKING:
    from collections.abc import Iterable

__all__ = ["refuse_unreadable_entries"]

_V4_BITS: Final = 32
"""How many bits an IPv4 prefix may name at most."""

_V6_BITS: Final = 128
"""How many bits an IPv6 prefix may name at most."""


def refuse_unreadable_entries(entries: Iterable[str]) -> None:
    """Refuse the first of ``entries`` that names no address and no network.

    Raises:
        InvalidConfigurationError: When an entry holds a comma, or is not an
            IPv4 or IPv6 address or network, naming the entry and the setting.
    """
    for entry in entries:
        if "," in entry:
            raise InvalidConfigurationError(
                f'The entry "{entry}" of "ip_whitelist" names several networks in one: write '
                "each address or network as an entry of its own.",
            )
        if not _is_readable(entry):
            raise InvalidConfigurationError(
                f'The entry "{entry}" of "ip_whitelist" is no IP address and no network in CIDR '
                'notation, such as "192.0.2.7" or "10.0.0.0/8"; it would allow nobody.',
            )


def _is_readable(entry: str) -> bool:
    """Tell whether ``entry`` is an IPv4 or IPv6 address, or a network of either."""
    address, separator, prefix = entry.partition("/")
    longest = _V6_BITS if address.count(":") > 1 else _V4_BITS
    if not _is_address(address, ipv6=longest == _V6_BITS):
        return False
    if not separator:
        return True
    return prefix.isascii() and prefix.isdigit() and int(prefix) <= longest


def _is_address(text: str, *, ipv6: bool) -> bool:
    """Tell whether ``text`` is an address of the version asked, a zone refused."""
    if "%" in text:
        return False
    try:
        _ = IPv6Address(text) if ipv6 else IPv4Address(text)
    except ValueError:
        return False
    return True
