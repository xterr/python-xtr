"""What a check of an authenticator's signature counter answers to."""

from __future__ import annotations

from xtr_security_webauthn.counter.counter_checker_interface import CounterCheckerInterface
from xtr_security_webauthn.counter.throw_exception_if_invalid import ThrowExceptionIfInvalid


def test_the_shipped_check_satisfies_it() -> None:
    assert isinstance(ThrowExceptionIfInvalid(), CounterCheckerInterface)
