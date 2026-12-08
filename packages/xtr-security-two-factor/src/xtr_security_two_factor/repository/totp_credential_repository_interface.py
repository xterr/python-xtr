"""Where authenticator-app enrolments are read, written, removed, and their time steps claimed."""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol, runtime_checkable

if TYPE_CHECKING:
    from datetime import datetime

    from xtr_security_two_factor.model.totp_credential_interface import TotpCredentialInterface

__all__ = ["TotpCredentialRepositoryInterface"]


@runtime_checkable
class TotpCredentialRepositoryInterface(Protocol):
    """Reads and writes the users' authenticator-app enrolments, and claims a time step once.

    A user has one enrolment per realm: saving another replaces it.

    :meth:`claim_time_step` is the reason this is more than a store. A code is
    good for one time step, and two sign-ins submitting the same code at once
    could both read the enrolment as never having seen that step. Claiming
    decides and writes in one step and reports which caller won, so a code is
    accepted once. An implementation must therefore claim conditionally — one
    statement that records the step only where none as late was recorded, and
    reports whether it changed anything — rather than reading the enrolment,
    checking it and saving it back.
    """

    async def find(self, realm: str, user_identifier: str) -> TotpCredentialInterface | None:
        """Return the enrolment of ``user_identifier`` in ``realm``, or ``None``."""
        ...

    async def save(self, credential: TotpCredentialInterface) -> None:
        """Store ``credential`` as the enrolment of its user in its realm.

        New or already known: an enrolment saved again keeps what changed on
        it, and one saved for a user who had another replaces it.
        """
        ...

    async def remove(self, credential: TotpCredentialInterface) -> None:
        """Forget ``credential``; forgetting one that is not stored is no error.

        Only that enrolment goes: one that replaced it since stays.
        """
        ...

    async def claim_time_step(
        self,
        credential: TotpCredentialInterface,
        time_step: int,
        used_at: datetime,
    ) -> bool:
        """Record that a code of ``time_step`` was accepted at ``used_at``, in one step.

        When this call wins, the enrolment handed in records the step too.

        Returns:
            Whether this call is what claimed it: ``True`` when no code of
            that step or a later one had been accepted, ``False`` when one had,
            or when the enrolment is not stored.
        """
        ...
