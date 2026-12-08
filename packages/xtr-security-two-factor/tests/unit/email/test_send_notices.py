"""What a page learns of the last email of a sign-in code: sent again, or not sent at all."""

from __future__ import annotations

import pytest
from xtr_http_foundation import MemorySessionStorage, Session

from xtr_security_two_factor.email._send_notices import (
    SendNotice,
    forget_send_notice,
    note_resent,
    note_send_failed,
    read_send_notice,
)

pytestmark = pytest.mark.anyio


async def test_a_code_sent_again_is_told() -> None:
    session = Session(MemorySessionStorage())

    await note_resent(session)

    assert await read_send_notice(session) == SendNotice(resent=True)


async def test_a_code_sent_again_is_told_once() -> None:
    session = Session(MemorySessionStorage())
    await note_resent(session)

    _ = await read_send_notice(session)

    assert await read_send_notice(session) == SendNotice()


async def test_a_code_the_mailer_could_not_send_is_told_until_one_goes_out() -> None:
    session = Session(MemorySessionStorage())
    await note_send_failed(session)

    first = await read_send_notice(session)
    again = await read_send_notice(session)

    assert (first, again) == (SendNotice(send_failed=True), SendNotice(send_failed=True))


async def test_a_code_sent_again_ends_the_failure_told_before() -> None:
    session = Session(MemorySessionStorage())
    await note_send_failed(session)

    await note_resent(session)

    assert await read_send_notice(session) == SendNotice(resent=True)


async def test_a_notice_forgotten_tells_nothing() -> None:
    session = Session(MemorySessionStorage())
    await note_send_failed(session)

    await forget_send_notice(session)

    assert await read_send_notice(session) == SendNotice()


async def test_a_session_keeping_something_else_under_the_key_tells_nothing() -> None:
    session = Session(MemorySessionStorage())
    await session.set("_two_factor.email_send_notice", "garbled")

    assert await read_send_notice(session) == SendNotice()
