"""Forgetting every second factor a user holds, in one call."""

from __future__ import annotations

from xtr_event_dispatcher import EventDispatcher

from xtr_security_two_factor.service.credentials_revoker import CredentialsRevoker
from xtr_security_two_factor.service.credentials_revoker_interface import (
    CredentialsRevokerInterface,
)


def test_the_shipped_revoker_answers_to_it() -> None:
    assert isinstance(CredentialsRevoker(EventDispatcher()), CredentialsRevokerInterface)


def test_an_object_forgetting_nothing_does_not() -> None:
    assert not isinstance(object(), CredentialsRevokerInterface)
