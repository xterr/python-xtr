"""A sign-in answered by answers of the request, served: each request builds its own."""

from __future__ import annotations

import pytest

from tests.fixtures.passkey_app.config import SCOPED_ANSWERS_ENV
from tests.fixtures.passkey_app.services import ANSWERED_BY
from tests.support.served_passkeys import CHECK, Stores, challenge_of, options, serving, signed_in

pytestmark = pytest.mark.anyio


async def test_each_sign_in_is_answered_by_an_answer_of_its_own_request() -> None:
    ANSWERED_BY.clear()
    stores = Stores()
    async with serving(stores, env=SCOPED_ANSWERS_ENV) as client:
        credential = await stores.holding()
        first = await signed_in(client, stores, credential)
        second = await signed_in(client, stores, credential)

    assert (first.status_code, second.status_code) == (299, 299)
    assert [kind for kind, _ in ANSWERED_BY] == ["signed_in", "signed_in"]
    assert ANSWERED_BY[0][1] is not ANSWERED_BY[1][1]


async def test_each_refusal_is_answered_by_an_answer_of_its_own_request() -> None:
    ANSWERED_BY.clear()
    stores = Stores()
    async with serving(stores, env=SCOPED_ANSWERS_ENV) as client:
        credential = await stores.holding()
        statuses: list[int] = []
        for _attempt in range(2):
            challenge = challenge_of(await options(client))
            assertion = stores.authenticator.get(credential, challenge, rp_id="evil.test")
            statuses.append((await client.post(CHECK, json=assertion)).status_code)

    assert statuses == [498, 498]
    assert [kind for kind, _ in ANSWERED_BY] == ["refused", "refused"]
    assert ANSWERED_BY[0][1] is not ANSWERED_BY[1][1]
