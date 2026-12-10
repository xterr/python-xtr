"""The attestation formats a registration may use, each with its verifier."""

from __future__ import annotations

from typing import TYPE_CHECKING, final

from xtr_security_webauthn.exception.unsupported_feature_error import UnsupportedFeatureError

from .apple_attestation_statement_support import AppleAttestationStatementSupport
from .fido_u2f_attestation_statement_support import FidoU2fAttestationStatementSupport
from .none_attestation_statement_support import NoneAttestationStatementSupport
from .packed_attestation_statement_support import PackedAttestationStatementSupport
from .tpm_attestation_statement_support import TpmAttestationStatementSupport

if TYPE_CHECKING:
    from collections.abc import Sequence

    from .attestation_statement_support_interface import AttestationStatementSupportInterface

__all__ = ["AttestationStatementSupportManager"]


@final
class AttestationStatementSupportManager:
    """Hands out the verifier of each attestation format accepted.

    By default every format the package verifies is accepted — ``none``,
    ``packed``, ``fido-u2f``, ``tpm`` and ``apple``; ``android-safetynet``,
    retired by its maker, never is. An application accepting fewer hands the
    manager the supports it keeps.
    """

    __slots__ = ("_supports",)

    def __init__(
        self, supports: Sequence[AttestationStatementSupportInterface] | None = None
    ) -> None:
        """Accept the formats ``supports`` verify, or every shipped one when none are given."""
        chosen: Sequence[AttestationStatementSupportInterface] = (
            supports
            if supports is not None
            else (
                NoneAttestationStatementSupport(),
                PackedAttestationStatementSupport(),
                FidoU2fAttestationStatementSupport(),
                TpmAttestationStatementSupport(),
                AppleAttestationStatementSupport(),
            )
        )
        self._supports: dict[str, AttestationStatementSupportInterface] = {
            support.name(): support for support in chosen
        }

    def formats(self) -> tuple[str, ...]:
        """Return the formats accepted, in the order the supports were given."""
        return tuple(self._supports)

    def get(self, fmt: str) -> AttestationStatementSupportInterface:
        """Return the verifier of ``fmt``.

        Raises:
            UnsupportedFeatureError: When the format is not accepted.
        """
        support = self._supports.get(fmt)
        if support is None:
            raise UnsupportedFeatureError(f"The attestation format {fmt!r} is not accepted.")
        return support
