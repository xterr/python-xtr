"""What a check of the page embedding a cross-origin ceremony answers to."""

from __future__ import annotations

from xtr_security_webauthn.ceremony_step.host_top_origin_validator import HostTopOriginValidator
from xtr_security_webauthn.ceremony_step.top_origin_validator_interface import (
    TopOriginValidatorInterface,
)


def test_the_shipped_validator_satisfies_it() -> None:
    assert isinstance(HostTopOriginValidator("https://top.test"), TopOriginValidatorInterface)
