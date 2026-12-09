"""The signature counter is weighed, unless neither side counts."""

from __future__ import annotations

from typing import TYPE_CHECKING, final

from xtr_security_webauthn.counter.throw_exception_if_invalid import ThrowExceptionIfInvalid

if TYPE_CHECKING:
    from xtr_security_webauthn.counter.counter_checker_interface import CounterCheckerInterface

    from .ceremony_context import CeremonyContext

__all__ = ["CheckCounter"]


@final
class CheckCounter:
    """Hands the signature counter to the counter checker, unless both counts are zero.

    An authenticator that does not count — a synced passkey — answers zero
    every time, against a record holding zero: there is nothing to weigh.
    """

    __slots__ = ("_checker",)

    def __init__(self, checker: CounterCheckerInterface | None = None) -> None:
        """Weigh counters with ``checker``, by default refusing one that did not rise."""
        self._checker: CounterCheckerInterface = (
            checker if checker is not None else ThrowExceptionIfInvalid()
        )

    def process(self, context: CeremonyContext) -> None:
        """Weigh the counter the assertion carried against the record's.

        Raises:
            CounterError: When the checker refuses it.
        """
        record = context.stored_record()
        sign_count = context.authenticator_data.sign_count
        if sign_count == 0 and record.get_sign_count() == 0:
            return
        self._checker.check(record, sign_count)
