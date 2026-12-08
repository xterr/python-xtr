"""Reading the allow list as the networks it names, and refusing an entry that names none."""

from __future__ import annotations

import pytest

from xtr_security_two_factor.exception import InvalidConfigurationError
from xtr_security_two_factor.ip_whitelist._entries import refuse_unreadable_entries


@pytest.mark.parametrize(
    "entry",
    ["192.0.2.7", "10.0.0.0/8", "0.0.0.0/0", "2001:db8::7", "2001:db8::/32", "::ffff:192.0.2.7"],
)
def test_an_address_or_a_network_is_read(entry: str) -> None:
    refuse_unreadable_entries([entry])


@pytest.mark.parametrize(
    "entry",
    [
        "",
        "office",
        "10.0.0.0/33",
        "2001:db8::/129",
        "10.0.0.0/ 8",
        "10.0.0.0/8.5",
        "192.0.2.7:80",
        "fe80::1%eth0",
        "300.0.0.1",
    ],
)
def test_an_entry_naming_no_address_and_no_network_is_refused_by_name(entry: str) -> None:
    with pytest.raises(InvalidConfigurationError, match="ip_whitelist") as refused:
        refuse_unreadable_entries(["10.0.0.0/8", entry])

    assert f'"{entry}"' in str(refused.value)


def test_entries_run_together_with_commas_are_refused() -> None:
    with pytest.raises(InvalidConfigurationError, match="several networks in one"):
        refuse_unreadable_entries(["10.0.0.1,10.0.0.2"])
