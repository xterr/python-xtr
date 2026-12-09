"""A routes file of the application's own, served: passkey routes moved, left out, added.

The page finds each route where the routes file put it, by the endpoint it
calls; a route the file left out is served nowhere; and a passkey route served
on a firewall running no passkeys answers as a server without it.
"""

from __future__ import annotations

from typing import Final, cast

import pytest

from tests.fixtures.rerouted_passkeys.routes import MOVED_UNDER, PLAIN_LIST
from tests.support.served_passkeys import Stores, json_of, serving, signed_in
from xtr_security_webauthn._base64url import base64url
from xtr_security_webauthn._endpoint_paths import LIST_PATH, REMOVE_PATH, RENAME_PATH, ROUTE_NAMES

pytestmark = pytest.mark.anyio

_FIXTURE: Final = "tests.fixtures.rerouted_passkeys"
_PAGE: Final = f"{MOVED_UNDER}/passkeys"


async def test_a_route_moved_under_a_prefix_is_served_there_and_found_by_the_page() -> None:
    stores = Stores()
    async with serving(stores, fixture=_FIXTURE) as client:
        credential = await stores.holding()
        _ = await signed_in(client, stores, credential)

        page = json_of(await client.get(_PAGE))
        renamed = await client.post(
            f"{MOVED_UNDER}{RENAME_PATH}",
            json={"credential_id": base64url(credential.credential_id), "label": "Phone"},
        )

    paths = cast("dict[str, object]", page["paths"])
    assert paths[ROUTE_NAMES[LIST_PATH]] == f"{MOVED_UNDER}{LIST_PATH}"
    assert paths[ROUTE_NAMES[RENAME_PATH]] == f"{MOVED_UNDER}{RENAME_PATH}"
    assert page["passkeys"] == 1
    assert renamed.json() == {"status": "renamed"}


async def test_a_route_the_routes_file_left_out_is_served_nowhere() -> None:
    stores = Stores()
    async with serving(stores, fixture=_FIXTURE) as client:
        credential = await stores.holding()
        _ = await signed_in(client, stores, credential)

        page = json_of(await client.get(_PAGE))
        answers = [
            await client.post(path, json={"credential_id": base64url(credential.credential_id)})
            for path in (REMOVE_PATH, f"{MOVED_UNDER}{REMOVE_PATH}")
        ]
        kept = await stores.records.find_one_by_credential_id(credential.credential_id)

    assert cast("dict[str, object]", page["paths"])[ROUTE_NAMES[REMOVE_PATH]] is None
    assert [answer.status_code for answer in answers] == [404, 404]
    assert kept is not None


async def test_a_firewall_running_no_passkeys_answers_as_a_server_without_the_route() -> None:
    stores = Stores()
    async with serving(stores, fixture=_FIXTURE) as client:
        _ = await signed_in(client, stores, await stores.holding())

        answer = await client.get(PLAIN_LIST)

    assert answer.status_code == 404
