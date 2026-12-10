"""A signature counter that did not rise refuses the sign-in."""

from __future__ import annotations

import datetime

import pytest
from xtr_logging_contracts import Level

from tests.support.recording_logger import RecordingLogger
from xtr_security_webauthn.counter.throw_exception_if_invalid import ThrowExceptionIfInvalid
from xtr_security_webauthn.exception import CounterError
from xtr_security_webauthn.model.credential_record import CredentialRecord


def _record(sign_count: int) -> CredentialRecord:
    return CredentialRecord(
        bytes(range(16)),
        b"\x02" * 32,
        b"\xa0",
        created_at=datetime.datetime(2026, 1, 1, tzinfo=datetime.UTC),
        sign_count=sign_count,
    )


def test_a_counter_that_rose_is_accepted() -> None:
    ThrowExceptionIfInvalid().check(_record(5), 6)


@pytest.mark.parametrize("sign_count", [5, 4, 0])
def test_a_counter_that_did_not_rise_is_refused(sign_count: int) -> None:
    with pytest.raises(CounterError):
        ThrowExceptionIfInvalid().check(_record(5), sign_count)


def test_a_refusal_is_logged_with_the_credential_masked() -> None:
    logger = RecordingLogger()

    with pytest.raises(CounterError):
        ThrowExceptionIfInvalid(logger).check(_record(5), 3)

    ((level, message, context),) = logger.records
    assert level is Level.WARNING
    assert "counter" in message
    assert context["credential_id"] == "AAECAw...(16 bytes)"
    assert context["stored_sign_count"] == 5
    assert context["sign_count"] == 3
