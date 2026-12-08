"""Emailed codes kept in this process, each spent and counted by exactly one caller."""

from __future__ import annotations

from typing import TYPE_CHECKING, final, override

from xtr_security_two_factor.repository.email_auth_code_repository_interface import (
    EmailAuthCodeRepositoryInterface,
)

if TYPE_CHECKING:
    from datetime import datetime

    from xtr_security_two_factor.model.email_auth_code_interface import EmailAuthCodeInterface

__all__ = ["EmailAuthCodeRepository"]


@final
class EmailAuthCodeRepository(EmailAuthCodeRepositoryInterface):
    """Holds the codes sent by email in a mapping, in the order they were issued, for one process.

    For tests and single-process demonstrations. :meth:`spend` and
    :meth:`record_failure` decide and write without awaiting anything in
    between, so within this process exactly one of two requests submitting
    the same code spends it, and concurrent wrong tries are counted one after
    another. Across processes it gives nothing, because there is nothing shared
    to race over.
    """

    __slots__ = ("_codes",)

    def __init__(self) -> None:
        """Hold no code yet."""
        self._codes: dict[str, EmailAuthCodeInterface] = {}

    @override
    def __repr__(self) -> str:
        """Name the type and how many codes are held, never whose."""
        return f"{type(self).__name__}(held={len(self._codes)})"

    @override
    async def find_active(
        self,
        realm: str,
        user_identifier: str,
        purpose: str,
        now: datetime,
    ) -> EmailAuthCodeInterface | None:
        """Return the live code of ``user_identifier`` in ``realm`` for ``purpose``, or ``None``."""
        live = [
            code
            for code in self._of(realm, user_identifier, purpose)
            if not code.is_used() and not code.is_expired(now)
        ]
        return _last_sent(live)

    @override
    async def find_last(
        self,
        realm: str,
        user_identifier: str,
        purpose: str,
    ) -> EmailAuthCodeInterface | None:
        """Return the code last sent to ``user_identifier`` in ``realm`` for ``purpose``."""
        return _last_sent(self._of(realm, user_identifier, purpose))

    @override
    async def issue(self, code: EmailAuthCodeInterface) -> None:
        """Store ``code``, spending every other unspent code of its user, realm and purpose."""
        for other in self._of(code.get_realm(), code.get_user_identifier(), code.get_purpose()):
            if other.get_identifier() != code.get_identifier() and not other.is_used():
                _ = other.use(code.get_sent_at())
        self._codes[code.get_identifier()] = code

    @override
    async def spend(self, code: EmailAuthCodeInterface, used_at: datetime) -> bool:
        """Record that ``code`` was spent, and say whether this call did."""
        stored = self._codes.get(code.get_identifier())
        if stored is None or stored.is_used():
            return False
        _ = stored.use(used_at)
        if code is not stored:
            _ = code.use(used_at)

        return True

    @override
    async def record_failure(
        self,
        code: EmailAuthCodeInterface,
        max_attempts: int,
        failed_at: datetime,
    ) -> int:
        """Count one wrong try against ``code``, spending it on the last one allowed."""
        stored = self._codes.get(code.get_identifier())
        if stored is None or stored.is_used():
            return 0
        _ = stored.record_failure(max_attempts, failed_at)
        if code is not stored:
            _ = code.record_failure(max_attempts, failed_at)

        return stored.get_attempts()

    @override
    async def remove_all(self, realm: str, user_identifier: str) -> None:
        """Forget every code of ``user_identifier`` in ``realm``, whatever it was sent for."""
        self._codes = {
            identifier: code
            for identifier, code in self._codes.items()
            if (code.get_realm(), code.get_user_identifier()) != (realm, user_identifier)
        }

    @override
    async def clear_expired(self, now: datetime) -> int:
        """Forget every code that has ended by ``now``, and return how many went."""
        kept = {
            identifier: code for identifier, code in self._codes.items() if not code.is_expired(now)
        }
        cleared = len(self._codes) - len(kept)
        self._codes = kept

        return cleared

    def _of(self, realm: str, user_identifier: str, purpose: str) -> list[EmailAuthCodeInterface]:
        """Return the codes of ``user_identifier`` in ``realm`` for ``purpose``, oldest first."""
        return [
            code
            for code in self._codes.values()
            if code.get_realm() == realm
            and code.get_user_identifier() == user_identifier
            and code.get_purpose() == purpose
        ]


def _last_sent(codes: list[EmailAuthCodeInterface]) -> EmailAuthCodeInterface | None:
    """Return the code of ``codes`` sent last — the one issued last among a tie — or ``None``."""
    last: EmailAuthCodeInterface | None = None
    for code in codes:
        if last is None or code.get_sent_at() >= last.get_sent_at():
            last = code
    return last
