"""Authenticator-app enrolments kept in this process, a time step claimed by exactly one caller."""

from __future__ import annotations

from typing import TYPE_CHECKING, final, override

from xtr_security_two_factor.repository.totp_credential_repository_interface import (
    TotpCredentialRepositoryInterface,
)

if TYPE_CHECKING:
    from datetime import datetime

    from xtr_security_two_factor.model.totp_credential_interface import TotpCredentialInterface

__all__ = ["TotpCredentialRepository"]


@final
class TotpCredentialRepository(TotpCredentialRepositoryInterface):
    """Holds each user's confirmed enrolment and the one begun, per realm, for one process.

    For tests and single-process demonstrations. :meth:`claim_time_step` decides
    and writes without awaiting anything in between, so within this process
    the two halves cannot be interleaved and exactly one of two sign-ins
    submitting the same code is told it claimed the step — the guarantee a
    conditional update gives against a database. Across processes it gives
    nothing, because there is nothing shared to race over.
    """

    __slots__ = ("_credentials",)

    def __init__(self) -> None:
        """Hold no enrolment yet."""
        self._credentials: dict[tuple[str, str, bool], TotpCredentialInterface] = {}

    @override
    def __repr__(self) -> str:
        """Name the type and how many enrolments are held, never whose."""
        return f"{type(self).__name__}(held={len(self._credentials)})"

    @override
    async def find(self, realm: str, user_identifier: str) -> TotpCredentialInterface | None:
        """Return the confirmed enrolment of ``user_identifier`` in ``realm``, or ``None``."""
        return self._credentials.get((realm, user_identifier, True))

    @override
    async def find_pending(
        self,
        realm: str,
        user_identifier: str,
    ) -> TotpCredentialInterface | None:
        """Return the enrolment ``user_identifier`` began in ``realm`` and never confirmed."""
        return self._credentials.get((realm, user_identifier, False))

    @override
    async def save(self, credential: TotpCredentialInterface) -> None:
        """Store ``credential`` as its user's enrolment of its standing, replacing that one."""
        held = self._held_key(credential)
        if held is not None:
            del self._credentials[held]
        self._credentials[_key_of(credential)] = credential

    @override
    async def remove(self, credential: TotpCredentialInterface) -> None:
        """Forget ``credential``, unless another enrolment replaced it since."""
        held = self._held_key(credential)
        if held is not None:
            del self._credentials[held]

    @override
    async def claim_time_step(
        self,
        credential: TotpCredentialInterface,
        time_step: int,
        used_at: datetime,
    ) -> bool:
        """Record that a code of ``time_step`` was accepted, and say whether this call did."""
        held = self._held_key(credential)
        if held is None:
            return False
        stored = self._credentials[held]
        if stored.is_time_step_used(time_step):
            return False
        _ = stored.use_time_step(time_step, used_at)
        if credential is not stored:
            _ = credential.use_time_step(time_step, used_at)

        return True

    def _held_key(self, credential: TotpCredentialInterface) -> tuple[str, str, bool] | None:
        """Return the key ``credential`` itself is held under, whichever its standing was."""
        for confirmed in (True, False):
            key = (credential.get_realm(), credential.get_user_identifier(), confirmed)
            held = self._credentials.get(key)
            if held is not None and held.get_identifier() == credential.get_identifier():
                return key
        return None


def _key_of(credential: TotpCredentialInterface) -> tuple[str, str, bool]:
    """Return what ``credential`` is held under: its realm, its user, and its standing."""
    return credential.get_realm(), credential.get_user_identifier(), credential.is_confirmed()
