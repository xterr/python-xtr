"""A fresh sign-in the client demanded, kept in the session for the request returning from it."""

from __future__ import annotations

from typing import Final

import pytest
from xtr_http_foundation import MemorySessionStorage, Session
from xtr_http_message import ServerRequest

from xtr_security_openid_connect_server.firewall._demanded_sign_in import (
    SESSION_KEY,
    DemandedSignIn,
    forget_demand,
    keep_demand,
    kept_demand,
)
from xtr_security_openid_connect_server.prompt import RE_AUTHENTICATION_PROMPT_LOGIN

pytestmark = pytest.mark.anyio

_TARGET: Final = "/authorize?response_type=code&client_id=my-client&state=xyz"
_DEMAND: Final = DemandedSignIn(_TARGET, 1_700_000_000, RE_AUTHENTICATION_PROMPT_LOGIN)


async def test_a_demand_kept_is_read_back() -> None:
    session = Session(MemorySessionStorage())

    await keep_demand(session, _DEMAND)

    assert await kept_demand(session) == _DEMAND


async def test_a_session_keeping_none_reads_as_none() -> None:
    assert await kept_demand(Session(MemorySessionStorage())) is None


async def test_a_demand_kept_honoured_is_read_back_honoured() -> None:
    session = Session(MemorySessionStorage())
    honoured = DemandedSignIn(_TARGET, 1_700_000_000, RE_AUTHENTICATION_PROMPT_LOGIN, honoured=True)

    await keep_demand(session, honoured)

    assert await kept_demand(session) == honoured


async def test_a_demand_forgotten_is_kept_no_more() -> None:
    session = Session(MemorySessionStorage())
    await keep_demand(session, _DEMAND)

    await forget_demand(session)

    assert not await session.has(SESSION_KEY)


@pytest.mark.parametrize(
    "kept",
    [
        "a demand",
        {"target": _TARGET, "asked_at": "1700000000", "reason": RE_AUTHENTICATION_PROMPT_LOGIN},
        {"target": _TARGET, "asked_at": True, "reason": RE_AUTHENTICATION_PROMPT_LOGIN},
        {"target": _TARGET, "asked_at": 1_700_000_000},
        {
            "target": _TARGET,
            "asked_at": 1_700_000_000,
            "reason": RE_AUTHENTICATION_PROMPT_LOGIN,
            "honoured": "yes",
        },
    ],
    ids=["no-mapping", "text-time", "boolean-time", "no-reason", "text-honoured"],
)
async def test_anything_else_kept_under_its_name_reads_as_none(kept: object) -> None:
    session = Session(MemorySessionStorage())
    await session.set(SESSION_KEY, kept)

    assert await kept_demand(session) is None


def test_the_request_kept_returns_to_it() -> None:
    assert _DEMAND.is_returned_to_by(ServerRequest("GET", _TARGET))


def test_the_request_kept_with_its_parameters_reordered_returns_to_it() -> None:
    reordered = "/authorize?state=xyz&client_id=my-client&response_type=code"

    assert _DEMAND.is_returned_to_by(ServerRequest("GET", reordered))


@pytest.mark.parametrize(
    "requested",
    [
        "/authorize?response_type=code&client_id=my-client&state=abc",
        "/authorize?response_type=code&client_id=my-client&state=xyz&prompt=consent",
        "/authorize?response_type=code&client_id=my-client",
        "/token?response_type=code&client_id=my-client&state=xyz",
    ],
    ids=["another-value", "one-more-parameter", "one-parameter-less", "another-path"],
)
def test_any_other_request_returns_to_none(requested: str) -> None:
    assert not _DEMAND.is_returned_to_by(ServerRequest("GET", requested))
