"""Where the email addresses codes are sent to are read, written, confirmed and forgotten."""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol, runtime_checkable

if TYPE_CHECKING:
    from datetime import datetime

    from xtr_security_two_factor.model.email_credential_interface import EmailCredentialInterface

__all__ = ["EmailCredentialRepositoryInterface"]


@runtime_checkable
class EmailCredentialRepositoryInterface(Protocol):
    """Reads and writes the users' email addresses, and confirms a begun one once.

    A user has at most two addresses per realm: the one confirmed — the one a
    sign-in sends its code to — and one begun and not confirmed yet. Beginning
    another leaves the confirmed one working until the new one is confirmed,
    so an address abandoned halfway never switches the factor off. Saving an
    address replaces the user's address of the same standing: a begun one the
    begun one, a confirmed one the confirmed one.

    :meth:`confirm` decides and writes in one step: two requests confirming
    the same begun address at once must not both promote it, and one that
    lost to a newer address begun since must promote nothing. An
    implementation must therefore confirm conditionally — a statement that
    changes the begun row only while it is still the begun one, and reports
    whether it changed anything — rather than reading the address, checking
    it and saving it back.

    :meth:`mark_used` is held to the same rule: a sign-in reads the address,
    checks the code and records the use, and a new address confirmed in
    between must stay the user's. Saving the address read whole would bring
    the replaced one back.
    """

    async def find(self, realm: str, user_identifier: str) -> EmailCredentialInterface | None:
        """Return the confirmed address of ``user_identifier`` in ``realm``, or ``None``.

        The one a sign-in sends its code to; an address begun and not
        confirmed yet is never this one.
        """
        ...

    async def find_pending(
        self,
        realm: str,
        user_identifier: str,
    ) -> EmailCredentialInterface | None:
        """Return the address ``user_identifier`` began in ``realm`` and never confirmed."""
        ...

    async def save(self, credential: EmailCredentialInterface) -> None:
        """Store ``credential`` as its user's address of its standing in its realm.

        New or already known: an address saved again keeps what changed on it.
        A begun one replaces the user's begun address, leaving the confirmed
        one as it is; a confirmed one replaces the user's confirmed address.
        """
        ...

    async def confirm(self, pending: EmailCredentialInterface, confirmed_at: datetime) -> bool:
        """Promote the begun address ``pending`` to its user's confirmed one, in one step.

        The confirmed address it replaces is forgotten. When this call wins,
        the address handed in records the confirmation too.

        Returns:
            Whether this call is what confirmed it: ``True`` when ``pending``
            was still stored as its user's begun address, ``False`` when it
            was confirmed already, replaced by another one begun since,
            removed, or never stored.
        """
        ...

    async def mark_used(self, credential: EmailCredentialInterface, used_at: datetime) -> None:
        """Record that a code sent to ``credential`` signed its user in at ``used_at``.

        Only the stored row of that address changes, and only while it is
        still its user's confirmed one: an address replaced or removed since
        is never written back, and nothing else on the row is touched. When
        the row changed, the address handed in records the use too.
        """
        ...

    async def remove(self, credential: EmailCredentialInterface) -> None:
        """Forget ``credential``; forgetting one that is not stored is no error.

        Only that address goes: one that replaced it since stays.
        """
        ...

    async def remove_all(self, realm: str, user_identifier: str) -> None:
        """Forget every address of ``user_identifier`` in ``realm``, confirmed or begun."""
        ...
