"""The verification every shipped format shares: python-fido2's, through the adapter."""

from __future__ import annotations

from typing import ClassVar, final

import pytest

from tests.fixtures.attestation_vectors import ANDROID_SAFETYNET, NONE, PACKED_BASIC
from xtr_security_webauthn.attestation_statement._fido2_attestation_statement_support import (
    Fido2AttestationStatementSupport,
)
from xtr_security_webauthn.attestation_type import AttestationType
from xtr_security_webauthn.exception import (
    AttestationStatementError,
    AuthenticatorResponseVerificationError,
    UnsupportedFeatureError,
)


@final
class _PackedSupport(Fido2AttestationStatementSupport):
    """A support naming a shipped format, as each shipped subclass does."""

    __slots__ = ()

    FORMAT: ClassVar[str] = "packed"


@final
class _SafetynetSupport(Fido2AttestationStatementSupport):
    """A support naming a format fido2 reads and the package refuses."""

    __slots__ = ()

    FORMAT: ClassVar[str] = "android-safetynet"


def test_it_is_named_after_the_format_its_subclass_names() -> None:
    assert _PackedSupport().name() == "packed"


def test_it_hands_back_what_the_statement_proved() -> None:
    statement = _PackedSupport().verify(
        PACKED_BASIC.attestation_object(), PACKED_BASIC.client_data_hash
    )

    assert statement.fmt == "packed"
    assert statement.attestation_type is AttestationType.BASIC
    assert len(statement.trust_path) == 1


def test_a_statement_of_another_format_is_refused_before_it_is_verified() -> None:
    with pytest.raises(UnsupportedFeatureError, match="'none' statement"):
        _ = _PackedSupport().verify(NONE.attestation_object(), NONE.client_data_hash)


def test_a_statement_that_does_not_verify_is_refused() -> None:
    attestation_object = PACKED_BASIC.attestation_object()

    with pytest.raises(AttestationStatementError):
        _ = _PackedSupport().verify(attestation_object, b"\x00" * 32)


def test_an_object_that_does_not_parse_is_refused() -> None:
    with pytest.raises(AuthenticatorResponseVerificationError):
        _ = _PackedSupport().verify(b"not cbor", PACKED_BASIC.client_data_hash)


def test_a_format_of_its_own_the_package_does_not_accept_is_still_refused() -> None:
    attestation_object = ANDROID_SAFETYNET.attestation_object()

    with pytest.raises(UnsupportedFeatureError):
        _ = _SafetynetSupport().verify(attestation_object, ANDROID_SAFETYNET.client_data_hash)
