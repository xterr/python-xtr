"""What a check of an authenticator's signature counter answers to."""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol, runtime_checkable

if TYPE_CHECKING:
    from xtr_security_webauthn.model.credential_record_interface import CredentialRecordInterface

__all__ = ["CounterCheckerInterface"]


@runtime_checkable
class CounterCheckerInterface(Protocol):
    """Weighs a signature counter against the one the credential record holds.

    An authenticator that counts raises the count each signature; a count that
    did not rise is WebAuthn's sign of a cloned authenticator, and what to do
    about it is the relying party's call. The ceremony asks only when either
    count is above zero: an authenticator that does not count — a synced
    passkey — always answers zero.
    """

    def check(self, record: CredentialRecordInterface, sign_count: int) -> None:
        """Weigh ``sign_count``, which an assertion carried, against ``record``'s.

        Raises:
            CounterError: When the sign-in is refused for it.
        """
        ...
