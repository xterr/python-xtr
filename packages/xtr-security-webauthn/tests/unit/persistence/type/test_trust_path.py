"""The column an attestation's certificates are kept in."""

from __future__ import annotations

import pytest
from sqlalchemy.dialects import sqlite

from xtr_security_webauthn.exception import InvalidDataError
from xtr_security_webauthn.persistence.type.trust_path import TrustPath

_DIALECT = sqlite.dialect()


def test_the_certificates_are_written_as_base64url_in_order() -> None:
    assert TrustPath().process_bind_param((b"\x30\x01", b"\xff\xfe"), _DIALECT) == "MAE,__4"


def test_no_certificate_is_written_as_empty_text() -> None:
    assert TrustPath().process_bind_param((), _DIALECT) == ""


def test_what_was_written_reads_back_as_the_certificates() -> None:
    assert TrustPath().process_result_value("MAE,__4", _DIALECT) == (b"\x30\x01", b"\xff\xfe")


def test_empty_text_reads_back_as_no_certificate() -> None:
    assert TrustPath().process_result_value("", _DIALECT) == ()


def test_nothing_is_kept_as_nothing() -> None:
    assert TrustPath().process_bind_param(None, _DIALECT) is None
    assert TrustPath().process_result_value(None, _DIALECT) is None


def test_text_holding_anything_but_base64url_is_refused() -> None:
    with pytest.raises(InvalidDataError, match="trust path"):
        _ = TrustPath().process_result_value("MAE,not base64!", _DIALECT)
