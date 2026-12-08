"""The codes the tests compute are the ones an authenticator app shows."""

from __future__ import annotations

from datetime import UTC, datetime

from tests.support.totp import code_at


def test_it_computes_the_code_rfc_6238_gives_for_its_first_instant() -> None:
    assert code_at(datetime.fromtimestamp(59, tz=UTC), digits=8) == "94287082"


def test_a_code_has_the_digits_asked_for() -> None:
    assert len(code_at(datetime.fromtimestamp(59, tz=UTC))) == 6
