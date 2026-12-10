"""The column a passkey's transports are kept in, one text naming each."""

from __future__ import annotations

from sqlalchemy.dialects import sqlite

from xtr_security_webauthn.authenticator_transport import AuthenticatorTransport
from xtr_security_webauthn.persistence.type.transports import Transports

_DIALECT = sqlite.dialect()


def test_the_transports_are_written_as_their_names_in_order() -> None:
    bound = Transports().process_bind_param(
        (AuthenticatorTransport.INTERNAL, AuthenticatorTransport.HYBRID), _DIALECT
    )

    assert bound == "internal,hybrid"


def test_no_transport_is_written_as_empty_text() -> None:
    assert Transports().process_bind_param((), _DIALECT) == ""


def test_what_was_written_reads_back_as_the_transports() -> None:
    read = Transports().process_result_value("usb,smart-card", _DIALECT)

    assert read == (AuthenticatorTransport.USB, AuthenticatorTransport.SMART_CARD)


def test_empty_text_reads_back_as_no_transport() -> None:
    assert Transports().process_result_value("", _DIALECT) == ()


def test_nothing_is_kept_as_nothing() -> None:
    assert Transports().process_bind_param(None, _DIALECT) is None
    assert Transports().process_result_value(None, _DIALECT) is None
