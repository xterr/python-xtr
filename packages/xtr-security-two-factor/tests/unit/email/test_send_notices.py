"""What a page learns, once, of the last email of a sign-in code."""

from __future__ import annotations

import pytest
from xtr_http_foundation import MemorySessionStorage, Session

from xtr_security_two_factor.email._send_notices import (
    SendNotice,
    note_resent,
    note_retry_until,
    note_send_failed,
    take_send_notice,
)

pytestmark = pytest.mark.anyio


async def test_a_code_sent_again_is_told() -> None:
    session = Session(MemorySessionStorage())

    await note_resent(session)

    assert await take_send_notice(session) == SendNotice(resent=True)


async def test_a_code_the_mailer_could_not_send_is_told() -> None:
    session = Session(MemorySessionStorage())

    await note_send_failed(session)

    assert await take_send_notice(session) == SendNotice(send_failed=True)


async def test_a_wait_is_told_with_its_end() -> None:
    session = Session(MemorySessionStorage())

    await note_retry_until(session, 1_700_000_060)

    assert await take_send_notice(session) == SendNotice(retry_until=1_700_000_060)


async def test_a_notice_is_told_once() -> None:
    session = Session(MemorySessionStorage())
    await note_resent(session)

    _ = await take_send_notice(session)

    assert await take_send_notice(session) == SendNotice()


async def test_a_session_keeping_something_else_under_the_key_tells_nothing() -> None:
    session = Session(MemorySessionStorage())
    await session.set("_two_factor.email_send_notice", "garbled")

    assert await take_send_notice(session) == SendNotice()


async def test_the_last_notice_replaces_the_one_before() -> None:
    session = Session(MemorySessionStorage())
    await note_send_failed(session)

    await note_resent(session)

    assert await take_send_notice(session) == SendNotice(resent=True)
