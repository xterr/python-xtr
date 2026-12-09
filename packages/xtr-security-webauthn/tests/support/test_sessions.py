"""Requests in a session, and the same session reattached by a later request."""

from __future__ import annotations

import pytest
from xtr_http_foundation import MemorySessionStorage, Session
from xtr_security_http.parked_session import parked_session_of
from xtr_security_http.security_request_attributes import SecurityRequestAttributes

from tests.support.sessions import a_request, a_state_bag, in_a_session, reattached

pytestmark = pytest.mark.anyio


def test_a_request_alone_is_in_no_session() -> None:
    request = a_request()

    assert request.get_method() == "POST"
    assert parked_session_of(request) is None


def test_a_request_in_a_session_carries_it_parked() -> None:
    session = Session(MemorySessionStorage())

    assert parked_session_of(in_a_session(session)) is session


def test_a_state_bag_carries_the_session_a_request_wrapping_it_finds() -> None:
    session = Session(MemorySessionStorage())
    bag = a_state_bag(session)

    wrapped = a_request().with_attribute(SecurityRequestAttributes.STATE_BAG, bag)

    assert parked_session_of(wrapped) is session


async def test_a_reattached_session_reads_what_the_first_saved() -> None:
    sessions = MemorySessionStorage()
    first = Session(sessions)
    await first.set("seen", "yes")
    await first.save()

    later = reattached(sessions, first)

    assert later is not first
    assert later.get_id() == first.get_id()
    assert await later.get("seen") == "yes"


async def test_a_reattached_session_misses_what_the_first_never_saved() -> None:
    sessions = MemorySessionStorage()
    first = Session(sessions)
    await first.set("seen", "yes")
    await first.save()
    await first.set("unsaved", "no")

    assert await reattached(sessions, first).get("unsaved") is None
