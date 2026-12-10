"""A challenge too short to be unguessable is no challenge."""

from __future__ import annotations

import pytest

from xtr_security_webauthn._challenge import MIN_CHALLENGE_LENGTH, check_challenge
from xtr_security_webauthn.exception import InvalidDataError


def test_sixteen_bytes_are_enough() -> None:
    check_challenge(bytes(MIN_CHALLENGE_LENGTH), "the options")


def test_fifteen_bytes_are_refused_naming_where() -> None:
    with pytest.raises(InvalidDataError, match="the options"):
        check_challenge(bytes(15), "the options")
