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
    """Holds one enrolment per user and realm in a mapping, for one process.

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
        self._credentials: dict[tuple[str, str], TotpCredentialInterface] = {}

    @override
    def __repr__(self) -> str:
        """Name the type and how many enrolments are held, never whose."""
        return f"{type(self).__name__}(held={len(self._credentials)})"

    @override
    async def find(self, realm: str, user_identifier: str) -> TotpCredentialInterface | None:
        """Return the enrolment of ``user_identifier`` in ``realm``, or ``None``."""
        return self._credentials.get((realm, user_identifier))

    @override
    async def save(self, credential: TotpCredentialInterface) -> None:
        """Store ``credential`` as the enrolment of its user in its realm, replacing any other."""
        self._credentials[_key_of(credential)] = credential

    @override
    async def remove(self, credential: TotpCredentialInterface) -> None:
        """Forget ``credential``, unless another enrolment replaced it since."""
        if self._stored(credential) is not None:
            del self._credentials[_key_of(credential)]

    @override
    async def claim_time_step(
        self,
        credential: TotpCredentialInterface,
        time_step: int,
        used_at: datetime,
    ) -> bool:
        """Record that a code of ``time_step`` was accepted, and say whether this call did."""
        stored = self._stored(credential)
        if stored is None or stored.is_time_step_used(time_step):
            return False
        _ = stored.use_time_step(time_step, used_at)
        if credential is not stored:
            _ = credential.use_time_step(time_step, used_at)

        return True

    def _stored(self, credential: TotpCredentialInterface) -> TotpCredentialInterface | None:
        """Return the enrolment held for ``credential``'s user, when it is that very enrolment."""
        stored = self._credentials.get(_key_of(credential))
        if stored is None or stored.get_identifier() != credential.get_identifier():
            return None

        return stored


def _key_of(credential: TotpCredentialInterface) -> tuple[str, str]:
    """Return what ``credential`` is held under: its realm and its user."""
    return credential.get_realm(), credential.get_user_identifier()
