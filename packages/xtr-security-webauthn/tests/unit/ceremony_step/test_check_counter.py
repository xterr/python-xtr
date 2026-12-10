"""The signature counter is weighed, unless neither side counts."""

from __future__ import annotations

import pytest

from tests.support.ceremonies import CHALLENGE, USER_HANDLE, record_of, request_context
from tests.support.virtual_authenticator import VirtualAuthenticator
from xtr_security_webauthn.ceremony_step.check_counter import CheckCounter
from xtr_security_webauthn.exception import CounterError
from xtr_security_webauthn.model.credential_record_interface import CredentialRecordInterface


class _RecordingChecker:
    def __init__(self) -> None:
        self.calls: list[tuple[CredentialRecordInterface, int]] = []

    def check(self, record: CredentialRecordInterface, sign_count: int) -> None:
        self.calls.append((record, sign_count))


def test_two_zero_counters_are_not_weighed() -> None:
    authenticator = VirtualAuthenticator(counting=False)
    _, credential = authenticator.create(CHALLENGE, USER_HANDLE)
    checker = _RecordingChecker()

    CheckCounter(checker).process(
        request_context(authenticator.get(credential, CHALLENGE), record_of(credential))
    )

    assert checker.calls == []


def test_a_counter_above_zero_is_weighed_against_the_record() -> None:
    authenticator = VirtualAuthenticator()
    _, credential = authenticator.create(CHALLENGE, USER_HANDLE)
    record = record_of(credential, sign_count=5)
    checker = _RecordingChecker()

    CheckCounter(checker).process(
        request_context(authenticator.get(credential, CHALLENGE, sign_count=6), record)
    )

    assert checker.calls == [(record, 6)]


def test_by_default_a_counter_that_did_not_rise_is_refused() -> None:
    authenticator = VirtualAuthenticator()
    _, credential = authenticator.create(CHALLENGE, USER_HANDLE)
    document = authenticator.get(credential, CHALLENGE, sign_count=5)

    with pytest.raises(CounterError):
        CheckCounter().process(request_context(document, record_of(credential, sign_count=5)))
