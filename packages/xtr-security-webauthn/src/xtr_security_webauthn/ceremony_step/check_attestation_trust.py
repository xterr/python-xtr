"""An attestation is trusted only when it is basic and chains to a configured root."""

from __future__ import annotations

from typing import TYPE_CHECKING, Final, final

from xtr_clock import SystemClock

from xtr_security_webauthn.attestation_type import AttestationType

from ._trust_path import chains_to_anchor, read_trust_anchors

if TYPE_CHECKING:
    from collections.abc import Sequence

    from xtr_clock import ClockInterface

    from .ceremony_context import CeremonyContext

__all__ = ["CheckAttestationTrust"]


_RS1: Final = -65535
"""The COSE algorithm RS1: a statement signed with it is never trusted, whatever it chains to."""


@final
class CheckAttestationTrust:
    """Records whether the attestation proves the key is held by a known make of hardware.

    Only a basic attestation whose certificates chain to a trust anchor the
    application configured is trusted; the authority types — an attestation
    authority's (``tpm``) and an anonymising one's (``apple``) — are accepted
    and never trusted in this version, and nothing else proves the make at all.
    A statement signed with RS1 is never trusted, whatever its chain.
    An untrusted attestation is no refusal: it decides only the proof a
    sign-in records.
    """

    __slots__ = ("_anchors", "_clock")

    def __init__(
        self, trust_anchors: Sequence[bytes] = (), clock: ClockInterface | None = None
    ) -> None:
        """Trust chains ending at ``trust_anchors``, DER, read as valid at the clock's now.

        Args:
            trust_anchors: The root certificates trusted, DER; an intermediate
                is trusted as itself when configured.
            clock: The reader of the current instant. Defaults to the system
                clock.

        Raises:
            InvalidConfigurationError: When an anchor does not read as a
                certificate: it would trust nothing, silently.
        """
        self._anchors: tuple[bytes, ...] = read_trust_anchors(trust_anchors)
        self._clock: ClockInterface = clock if clock is not None else SystemClock()

    def process(self, context: CeremonyContext) -> None:
        """Record whether the statement checked earlier is trusted."""
        context.attestation_trusted = (
            context.attestation_type is AttestationType.BASIC
            and context.attestation_algorithm != _RS1
            and chains_to_anchor(context.trust_path, self._anchors, self._clock.now())
        )
