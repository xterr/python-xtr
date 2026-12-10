"""A signature counter that did not rise refuses the sign-in."""

from __future__ import annotations

from typing import TYPE_CHECKING, final

from xtr_logging_contracts import NullLogger

from xtr_security_webauthn._masked import masked
from xtr_security_webauthn.exception.counter_error import CounterError

if TYPE_CHECKING:
    from xtr_logging_contracts import LoggerInterface

    from xtr_security_webauthn.model.credential_record_interface import CredentialRecordInterface

__all__ = ["ThrowExceptionIfInvalid"]


@final
class ThrowExceptionIfInvalid:
    """Refuses a sign-in whose counter is not above the one stored, and logs it.

    The strict reading of WebAuthn's clone signal: a credential whose counter
    went backwards, or stood still, may have been copied off its
    authenticator. The log names the credential masked, with both counts.
    """

    __slots__ = ("_logger",)

    def __init__(self, logger: LoggerInterface | None = None) -> None:
        """Log refusals to ``logger``, or nowhere."""
        self._logger: LoggerInterface = logger if logger is not None else NullLogger()

    def check(self, record: CredentialRecordInterface, sign_count: int) -> None:
        """Refuse ``sign_count`` unless it is above ``record``'s.

        Raises:
            CounterError: When it is not.
        """
        stored = record.get_sign_count()
        if sign_count > stored:
            return
        self._logger.warning(
            "A passkey's signature counter did not rise: the authenticator may be cloned.",
            {
                "credential_id": masked(record.get_credential_id()),
                "stored_sign_count": stored,
                "sign_count": sign_count,
            },
        )
        raise CounterError("The signature counter did not rise.")
