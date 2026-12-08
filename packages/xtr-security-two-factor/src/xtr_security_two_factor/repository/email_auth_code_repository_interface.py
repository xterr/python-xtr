"""Where emailed codes are issued, read, spent, counted and swept."""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol, runtime_checkable

if TYPE_CHECKING:
    from datetime import datetime

    from xtr_security_two_factor.model.email_auth_code_interface import EmailAuthCodeInterface

__all__ = ["EmailAuthCodeRepositoryInterface"]


@runtime_checkable
class EmailAuthCodeRepositoryInterface(Protocol):
    """Issues the codes sent by email, spends one at most once, and counts its wrong tries.

    One live code per user, realm and purpose: issuing a code spends every
    other unspent one of the same purpose, so an earlier email stops working
    the moment a newer one is sent.

    Two writes decide in one step, because two requests submitting at once
    could race over them. :meth:`spend` marks a code spent only where it is
    not, and reports whether it did, so a code lets in exactly one sign-in.
    :meth:`record_failure` counts a wrong try where the code is not spent and
    spends it on the last try allowed, so concurrent guesses can never take
    more tries than allowed between them. An implementation must make each a
    conditional statement, never a read, a check and a save.
    """

    async def find_active(
        self,
        realm: str,
        user_identifier: str,
        purpose: str,
        now: datetime,
    ) -> EmailAuthCodeInterface | None:
        """Return the live code of ``user_identifier`` in ``realm`` for ``purpose``, or ``None``.

        Live: neither spent nor ended by ``now`` — one ending at that very
        instant still holds.
        """
        ...

    async def find_last(
        self,
        realm: str,
        user_identifier: str,
        purpose: str,
    ) -> EmailAuthCodeInterface | None:
        """Return the code last sent to ``user_identifier`` in ``realm`` for ``purpose``.

        Spent or not, ended or not, as long as it is still stored: what a
        sender reads to tell how long ago the last email went out.
        """
        ...

    async def issue(self, code: EmailAuthCodeInterface) -> None:
        """Store ``code``, and spend every other unspent code of its user, realm and purpose.

        The others are recorded spent at the moment ``code`` was sent.
        """
        ...

    async def spend(self, code: EmailAuthCodeInterface, used_at: datetime) -> bool:
        """Record that ``code`` was spent at ``used_at``, in one step.

        When this call wins, the code handed in records it too.

        Returns:
            Whether this call is what spent it: ``True`` when the code was
            unspent, ``False`` when it was spent already or is not stored.
        """
        ...

    async def record_failure(
        self,
        code: EmailAuthCodeInterface,
        max_attempts: int,
        failed_at: datetime,
    ) -> int:
        """Count one wrong try against ``code``, in one step; spend it on the last one allowed.

        The ``max_attempts``-th wrong try spends the code, recorded at
        ``failed_at``. When this call counts, the code handed in records it too.

        Returns:
            The wrong tries now recorded against the code — ``max_attempts``
            once they spent it — or ``0`` when nothing was counted because
            the code was spent already or is not stored.
        """
        ...

    async def remove_all(self, realm: str, user_identifier: str) -> None:
        """Forget every code of ``user_identifier`` in ``realm``, whatever it was sent for."""
        ...

    async def clear_expired(self, now: datetime) -> int:
        """Forget every code that has ended by ``now``, and return how many went.

        A code ending at this very instant still holds, and is kept.
        """
        ...
