"""What one step of a ceremony answers to."""

from __future__ import annotations

from xtr_security_webauthn.ceremony_step.ceremony_context import CeremonyContext
from xtr_security_webauthn.ceremony_step.ceremony_step_interface import CeremonyStepInterface
from xtr_security_webauthn.ceremony_step.check_challenge import CheckChallenge


class _Step:
    def process(self, context: CeremonyContext) -> None:
        del context


def test_a_shipped_step_satisfies_it() -> None:
    assert isinstance(CheckChallenge(), CeremonyStepInterface)


def test_a_class_of_ones_own_with_process_satisfies_it() -> None:
    assert isinstance(_Step(), CeremonyStepInterface)
