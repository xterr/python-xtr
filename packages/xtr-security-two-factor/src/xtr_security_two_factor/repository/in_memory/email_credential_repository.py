"""Email addresses kept in this process, a begun one confirmed by exactly one caller."""

from __future__ import annotations

from typing import TYPE_CHECKING, Final, final, override

from xtr_security_two_factor.repository.email_credential_repository_interface import (
    EmailCredentialRepositoryInterface,
)

if TYPE_CHECKING:
    from datetime import datetime

    from xtr_security_two_factor.model.email_credential_interface import EmailCredentialInterface

__all__ = ["EmailCredentialRepository"]

_CONFIRMED: Final = True
"""The standing of the address a sign-in sends its code to."""

_BEGUN: Final = False
"""The standing of the address enrolled and not proven yet."""


@final
class EmailCredentialRepository(EmailCredentialRepositoryInterface):
    """Holds each user's confirmed address and the one begun, per realm, for one process.

    For tests and single-process demonstrations. :meth:`confirm` decides and
    writes without awaiting anything in between, so within this process
    exactly one of two requests confirming the same address promotes it — the
    guarantee a conditional update gives against a database. Across processes
    it gives nothing, because there is nothing shared to race over.
    """

    __slots__ = ("_credentials",)

    def __init__(self) -> None:
        """Hold no address yet."""
        self._credentials: dict[tuple[str, str, bool], EmailCredentialInterface] = {}

    @override
    def __repr__(self) -> str:
        """Name the type and how many addresses are held, never whose."""
        return f"{type(self).__name__}(held={len(self._credentials)})"

    @override
    async def find(self, realm: str, user_identifier: str) -> EmailCredentialInterface | None:
        """Return the confirmed address of ``user_identifier`` in ``realm``, or ``None``."""
        return self._credentials.get((realm, user_identifier, _CONFIRMED))

    @override
    async def find_pending(
        self,
        realm: str,
        user_identifier: str,
    ) -> EmailCredentialInterface | None:
        """Return the address ``user_identifier`` began in ``realm`` and never confirmed."""
        return self._credentials.get((realm, user_identifier, _BEGUN))

    @override
    async def save(self, credential: EmailCredentialInterface) -> None:
        """Store ``credential`` as its user's address of its standing, replacing that one."""
        held = self._held_key(credential)
        if held is not None:
            del self._credentials[held]
        self._credentials[_key_of(credential)] = credential

    @override
    async def confirm(self, pending: EmailCredentialInterface, confirmed_at: datetime) -> bool:
        """Promote ``pending`` while it is still its user's begun address; say whether this did."""
        begun = (pending.get_realm(), pending.get_user_identifier(), _BEGUN)
        stored = self._credentials.get(begun)
        if stored is None or stored.get_identifier() != pending.get_identifier():
            return False
        del self._credentials[begun]
        self._credentials[_key_of(stored.confirm(confirmed_at))] = stored
        if pending is not stored:
            _ = pending.confirm(confirmed_at)

        return True

    @override
    async def mark_used(self, credential: EmailCredentialInterface, used_at: datetime) -> None:
        """Record the use on ``credential`` while it is still its user's confirmed address."""
        confirmed = (credential.get_realm(), credential.get_user_identifier(), _CONFIRMED)
        stored = self._credentials.get(confirmed)
        if stored is None or stored.get_identifier() != credential.get_identifier():
            return
        _ = stored.use(used_at)
        if credential is not stored:
            _ = credential.use(used_at)

    @override
    async def remove(self, credential: EmailCredentialInterface) -> None:
        """Forget ``credential``, unless another address replaced it since."""
        held = self._held_key(credential)
        if held is not None:
            del self._credentials[held]

    @override
    async def remove_all(self, realm: str, user_identifier: str) -> None:
        """Forget every address of ``user_identifier`` in ``realm``, confirmed or begun."""
        for standing in (_CONFIRMED, _BEGUN):
            _ = self._credentials.pop((realm, user_identifier, standing), None)

    def _held_key(self, credential: EmailCredentialInterface) -> tuple[str, str, bool] | None:
        """Return the key ``credential`` itself is held under, whichever its standing was."""
        for standing in (_CONFIRMED, _BEGUN):
            key = (credential.get_realm(), credential.get_user_identifier(), standing)
            held = self._credentials.get(key)
            if held is not None and held.get_identifier() == credential.get_identifier():
                return key
        return None


def _key_of(credential: EmailCredentialInterface) -> tuple[str, str, bool]:
    """Return what ``credential`` is held under: its realm, its user, and its standing."""
    return credential.get_realm(), credential.get_user_identifier(), credential.is_confirmed()
