"""The attestation formats a registration may use, each with its verifier."""

from __future__ import annotations

import pytest

from xtr_security_webauthn.attestation_statement.attestation_statement_support_manager import (
    AttestationStatementSupportManager,
)
from xtr_security_webauthn.attestation_statement.none_attestation_statement_support import (
    NoneAttestationStatementSupport,
)
from xtr_security_webauthn.exception import UnsupportedFeatureError


def test_by_default_it_verifies_every_format_the_package_accepts() -> None:
    manager = AttestationStatementSupportManager()

    assert manager.formats() == ("none", "packed", "fido-u2f", "tpm", "apple")


def test_it_hands_out_the_verifier_of_a_format() -> None:
    support = NoneAttestationStatementSupport()

    assert AttestationStatementSupportManager([support]).get("none") is support


def test_a_format_it_was_not_given_is_unsupported() -> None:
    manager = AttestationStatementSupportManager([NoneAttestationStatementSupport()])

    with pytest.raises(UnsupportedFeatureError, match="packed"):
        _ = manager.get("packed")


def test_android_safetynet_is_never_among_the_defaults() -> None:
    with pytest.raises(UnsupportedFeatureError):
        _ = AttestationStatementSupportManager().get("android-safetynet")
