"""Passkeys served end to end: a browser signing in, registering and managing its passkeys.

Nothing here is a double but the authenticator: a kernel builds the container
with the passkey bundle, ``setup`` mounts the routes on a real application, and
a client drives it over ASGI, keeping the cookies a browser keeps, while a
virtual authenticator answers each ceremony as a browser's would. The stores are
the in-process ones, handed to the application so a test can seed and read them.
"""

from __future__ import annotations

import asyncio
from contextlib import asynccontextmanager
from typing import TYPE_CHECKING, Final, cast, final

import httpx
import pytest
from fastapi import FastAPI
from xtr_dependency_injection import Kernel
from xtr_http_kernel import setup
from xtr_http_kernel.testing import override_services

from tests.support.locators import OneServiceLocator
from tests.support.records import a_user_entity
from tests.support.virtual_authenticator import Flags, VirtualAuthenticator, VirtualCredential
from xtr_security_webauthn._base64url import base64url, decoded_base64url
from xtr_security_webauthn.bundle import WebauthnBundle
from xtr_security_webauthn.event_listener.passkey_token_refresh_listener import (
    PasskeyTokenRefreshListener,
)
from xtr_security_webauthn.model.credential_record import CredentialRecord
from xtr_security_webauthn.repository import in_memory
from xtr_security_webauthn.repository.credential_record_repository_interface import (
    CredentialRecordRepositoryInterface,
)
from xtr_security_webauthn.repository.public_key_credential_user_entity_repository_interface import (  # noqa: E501 -- a module path cannot wrap
    PublicKeyCredentialUserEntityRepositoryInterface,
)

if TYPE_CHECKING:
    from collections.abc import AsyncGenerator, Hashable

pytestmark = pytest.mark.anyio

_FIXTURE: Final = "tests.fixtures.passkey_app"
_HANDLE: Final = b"\x07" * 32
_OPTIONS: Final = "/login/passkey/options"
_CHECK: Final = "/login/passkey/check"
_GENERIC: Final = "Invalid credentials."


@final
class _Stores:
    """The in-process stores the application keeps its passkeys in, held by the test."""

    def __init__(self) -> None:
        self.records = in_memory.CredentialRecordRepository()
        self.entities = in_memory.PublicKeyCredentialUserEntityRepository()
        self.authenticator = VirtualAuthenticator()
        self.unreachable = False

    async def find_one_by_credential_id(self, credential_id: bytes) -> object:
        """Look a record up, as the store does — or fail, once it is made unreachable."""
        if self.unreachable:
            raise ConnectionError("The store is unreachable.")
        return await self.records.find_one_by_credential_id(credential_id)

    async def holding(
        self, *, realm: str = "default", flags: Flags | None = None
    ) -> VirtualCredential:
        """Register a passkey of ada's for ``realm``, as a registration would have; return it."""
        _, credential = self.authenticator.create(bytes(32), _HANDLE, flags=flags)
        if await self.entities.find_one_by_user_handle(_HANDLE) is None:
            assert await self.entities.save_user_entity(
                a_user_entity("ada", user_handle=_HANDLE, realm=realm)
            )
        await self.records.save_credential_record(
            CredentialRecord(
                credential.credential_id,
                _HANDLE,
                credential.public_key,
                created_at=a_user_entity().get_created_at(),
                backup_eligible=flags.backup_eligible if flags is not None else False,
                rp_id="testserver",
            )
        )
        return credential


@asynccontextmanager
async def _serving(
    stores: _Stores, *, refreshed_through: object | None = None
) -> AsyncGenerator[httpx.AsyncClient]:
    """Serve the fixture over ``stores``; a session's passkey is looked up through another store.

    The listener ending a session whose passkey was removed reads the passkeys
    through the repository's interface; handed ``refreshed_through``, it reads
    them there, and everything else reads the store itself.
    """
    app = FastAPI()
    setup(app, Kernel(_FIXTURE, env="test", debug=True, bundles={WebauthnBundle: {"all": True}}))
    overrides: dict[type | tuple[type, Hashable], object] = {
        CredentialRecordRepositoryInterface: stores.records,
        in_memory.CredentialRecordRepository: stores.records,
        PublicKeyCredentialUserEntityRepositoryInterface: stores.entities,
        in_memory.PublicKeyCredentialUserEntityRepository: stores.entities,
    }
    if refreshed_through is not None:
        lookups = cast("CredentialRecordRepositoryInterface", refreshed_through)
        overrides[PasskeyTokenRefreshListener] = PasskeyTokenRefreshListener(
            OneServiceLocator(lookups).as_locator()
        )
    with override_services(app, overrides):
        async with app.router.lifespan_context(app):
            transport = httpx.ASGITransport(app, raise_app_exceptions=False)
            async with httpx.AsyncClient(
                transport=transport, base_url="https://testserver"
            ) as client:
                yield client


async def _options(client: httpx.AsyncClient, body: object = None) -> dict[str, object]:
    answer = await client.post(_OPTIONS, json=body if body is not None else {})
    assert answer.status_code == 200, answer.text
    return _json(answer)


def _json(answer: httpx.Response) -> dict[str, object]:
    return cast("dict[str, object]", answer.json())


def _challenge(options: dict[str, object]) -> bytes:
    challenge = decoded_base64url(cast("str", options["challenge"]))
    assert challenge is not None
    return challenge


def _allowed(options: dict[str, object]) -> list[bytes]:
    allowed = cast("list[dict[str, str]]", options.get("allowCredentials", []))
    return [cast("bytes", decoded_base64url(entry["id"])) for entry in allowed]


async def _signed_in(
    client: httpx.AsyncClient,
    stores: _Stores,
    credential: VirtualCredential,
    *,
    body: object = None,
    flags: Flags | None = None,
) -> httpx.Response:
    challenge = _challenge(await _options(client, body))
    assertion = stores.authenticator.get(credential, challenge, flags=flags)
    return await client.post(_CHECK, json=assertion)


# Signing in


async def test_a_usernameless_sign_in_ends_in_the_ordinary_token_with_what_it_proved() -> None:
    stores = _Stores()
    async with _serving(stores) as client:
        credential = await stores.holding()

        answer = await _signed_in(client, stores, credential, flags=Flags())
        me = _json(await client.get("/me"))

    assert answer.status_code == 200, answer.text
    assert _json(answer)["status"] == "signed_in"
    assert me["user"] == "ada"
    assert me["token"] == "PostAuthenticationToken"
    attributes = cast("dict[str, object]", me["attributes"])
    assert attributes["webauthn_credential_id"] == base64url(credential.credential_id)
    assert me["proofs"] == ["mfa", "pop", "user"]


async def test_a_presence_only_synced_passkey_proves_swk_and_no_second_factor() -> None:
    stores = _Stores()
    async with _serving(stores) as client:
        synced = Flags(user_verified=False, backup_eligible=True, backup_state=True)
        credential = await stores.holding(flags=synced)

        _ = await _signed_in(client, stores, credential, flags=synced)
        me = _json(await client.get("/me"))

    assert me["proofs"] == ["swk", "user"]


async def test_the_options_are_never_cached_and_carry_their_timeout() -> None:
    async with _serving(_Stores()) as client:
        answer = await client.post(_OPTIONS, json={})

    assert "no-store" in answer.headers["cache-control"]
    assert answer.json()["timeout"] == 300_000


async def test_a_body_no_script_sent_is_refused_on_both_paths() -> None:
    async with _serving(_Stores()) as client:
        options = await client.post(_OPTIONS, content=b"{}", headers={"content-type": "text/plain"})
        check = await client.post(_CHECK, content=b"{}", headers={"content-type": "text/plain"})

    assert options.status_code == 400
    assert check.status_code == 401
    assert check.json() == {"error": _GENERIC}


async def test_users_holding_no_passkey_here_are_answered_alike() -> None:
    stores = _Stores()
    async with _serving(stores) as client:
        _ = await stores.holding()
        assert await stores.entities.save_user_entity(
            a_user_entity("grace", user_handle=b"\x05" * 32)
        )

        held = await _options(client, {"username": "ada"})
        others = [await _options(client, {"username": name}) for name in ("nobody", "grace")]

    for other in others:
        assert sorted(other) == sorted(held)
        assert _allowed(other)


async def test_a_decoy_posted_against_a_usernameless_sign_in_is_refused_generically() -> None:
    stores = _Stores()
    async with _serving(stores) as client:
        decoy = _allowed(await _options(client, {"username": "nobody"}))[0]
        _, forged = stores.authenticator.create(bytes(32), _HANDLE, credential_id=decoy)

        answer = await _signed_in(client, stores, forged)

    assert answer.status_code == 401
    assert answer.json() == {"error": _GENERIC}


async def test_an_unknown_passkey_in_a_usernameless_sign_in_is_named_back() -> None:
    stores = _Stores()
    async with _serving(stores) as client:
        _, unknown = stores.authenticator.create(bytes(32), _HANDLE)

        answer = await _signed_in(client, stores, unknown)

    assert answer.status_code == 401
    assert answer.json() == {
        "error": "unknown_credential",
        "credential_id": base64url(unknown.credential_id),
    }


async def test_a_passkey_of_another_realm_is_refused_generically() -> None:
    stores = _Stores()
    async with _serving(stores) as client:
        credential = await stores.holding(realm="staff")

        answer = await _signed_in(client, stores, credential)

    assert answer.status_code == 401
    assert answer.json() == {"error": _GENERIC}


async def test_an_assertion_replayed_is_refused() -> None:
    stores = _Stores()
    async with _serving(stores) as client:
        credential = await stores.holding()
        challenge = _challenge(await _options(client))
        assertion = stores.authenticator.get(credential, challenge)

        first = await client.post(_CHECK, json=assertion)
        again = await client.post(_CHECK, json=assertion)

    assert first.status_code == 200
    assert again.status_code == 401


async def test_an_assertion_from_another_origin_is_refused_whatever_the_host() -> None:
    stores = _Stores()
    async with _serving(stores) as client:
        credential = await stores.holding()
        challenge = _challenge(await _options(client))
        assertion = stores.authenticator.get(credential, challenge, origin="https://evil.test")

        answer = await client.post(_CHECK, json=assertion, headers={"host": "evil.test"})

    assert answer.status_code == 401
    assert answer.json() == {"error": _GENERIC}


async def test_a_request_needing_a_sign_in_is_answered_401_in_json() -> None:
    async with _serving(_Stores()) as client:
        answer = await client.get("/me")

    assert answer.status_code == 401
    assert answer.json() == {"error": "authentication_required"}


# Managing passkeys


async def _register(client: httpx.AsyncClient, stores: _Stores, label: str) -> httpx.Response:
    options = _json(await client.post("/account/passkeys/options", json={}))
    user = cast("dict[str, str]", options["user"])
    document, _ = stores.authenticator.create(
        _challenge(options), cast("bytes", decoded_base64url(user["id"]))
    )
    return await client.post(
        "/account/passkeys/register", json={"credential": document, "label": label}
    )


async def test_a_signed_in_user_registers_lists_renames_and_removes_a_passkey() -> None:
    stores = _Stores()
    async with _serving(stores) as client:
        first = await stores.holding()
        _ = await _signed_in(client, stores, first)

        registered = await _register(client, stores, "Laptop")
        added = cast("dict[str, object]", _json(registered)["passkey"])["id"]
        renamed = await client.post(
            "/account/passkeys/rename", json={"credential_id": added, "label": "Phone"}
        )
        listed = _json(await client.get("/account/passkeys/list"))
        removed = await client.post("/account/passkeys/remove", json={"credential_id": added})
        last = await client.post(
            "/account/passkeys/remove",
            json={"credential_id": base64url(first.credential_id)},
        )
        after = _json(await client.get("/account/passkeys/list"))

    assert registered.status_code == 201, registered.text
    assert "no-store" in registered.headers["cache-control"]
    assert renamed.json() == {"status": "renamed"}
    passkeys = cast("list[dict[str, object]]", listed["passkeys"])
    assert [entry["label"] for entry in passkeys] == ["", "Phone"]
    assert removed.json() == {"status": "removed", "last_passkey": False}
    assert (last.status_code, last.json()["error"]) == (409, "last_sign_in_method")
    signal = cast("dict[str, object]", after["signal"])
    assert signal["all_accepted_credential_ids"] == [base64url(first.credential_id)]


async def test_a_change_no_script_sent_is_refused() -> None:
    stores = _Stores()
    async with _serving(stores) as client:
        _ = await _signed_in(client, stores, await stores.holding())

        answer = await client.post(
            "/account/passkeys/options", content=b"{}", headers={"content-type": "text/plain"}
        )

    assert (answer.status_code, answer.json()["error"]) == (403, "invalid_csrf_token")


async def test_an_anonymous_request_to_the_routes_is_denied() -> None:
    async with _serving(_Stores()) as client:
        answer = await client.get("/account/passkeys/list")

    assert answer.status_code == 401


async def test_another_user_s_passkey_is_not_found() -> None:
    stores = _Stores()
    async with _serving(stores) as client:
        _ = await _signed_in(client, stores, await stores.holding())
        await stores.records.save_credential_record(
            CredentialRecord(
                b"\xbb" * 16, b"\x09" * 32, b"key", created_at=a_user_entity().get_created_at()
            )
        )

        answer = await client.post(
            "/account/passkeys/remove", json={"credential_id": base64url(b"\xbb" * 16)}
        )

    assert (answer.status_code, answer.json()["error"]) == (404, "credential_not_found")
    assert await stores.records.find_one_by_credential_id(b"\xbb" * 16) is not None


# Ending sessions


async def test_a_session_of_a_removed_passkey_is_signed_out_at_its_next_request() -> None:
    stores = _Stores()
    async with _serving(stores) as browser, _serving_beside(browser) as other:
        kept = await stores.holding()
        removed = await stores.holding()
        _ = await _signed_in(browser, stores, kept)
        _ = await _signed_in(other, stores, removed)

        answer = await browser.post(
            "/account/passkeys/remove", json={"credential_id": base64url(removed.credential_id)}
        )
        mine = await browser.get("/me")
        theirs = await other.get("/me")

    assert answer.json() == {"status": "removed", "last_passkey": False}
    assert mine.status_code == 200
    assert theirs.status_code == 401


@asynccontextmanager
async def _serving_beside(client: httpx.AsyncClient) -> AsyncGenerator[httpx.AsyncClient]:
    """Yield a second browser of the same application, its cookies its own."""
    async with httpx.AsyncClient(
        transport=client._transport, base_url="https://testserver"
    ) as other:
        yield other


async def test_two_submissions_of_one_assertion_sign_in_once() -> None:
    stores = _Stores()
    async with _serving(stores) as client:
        credential = await stores.holding()
        challenge = _challenge(await _options(client))
        assertion = stores.authenticator.get(credential, challenge)

        answers = await asyncio.gather(
            client.post(_CHECK, json=assertion), client.post(_CHECK, json=assertion)
        )

    assert sorted(answer.status_code for answer in answers) == [200, 401]


async def test_two_submissions_of_one_registration_store_one_passkey() -> None:
    stores = _Stores()
    async with _serving(stores) as client:
        _ = await _signed_in(client, stores, await stores.holding())
        options = _json(await client.post("/account/passkeys/options", json={}))
        user = cast("dict[str, str]", options["user"])
        document, made = stores.authenticator.create(
            _challenge(options), cast("bytes", decoded_base64url(user["id"]))
        )

        answers = await asyncio.gather(
            client.post("/account/passkeys/register", json={"credential": document}),
            client.post("/account/passkeys/register", json={"credential": document}),
        )
        held = await stores.records.find_all_for_user_entity(a_user_entity(user_handle=_HANDLE))

    first, second = sorted(answer.status_code for answer in answers)
    assert first == 201
    assert second in {409, 422}
    assert [record.get_credential_id() for record in held].count(made.credential_id) == 1


async def test_a_store_failing_while_a_session_is_refreshed_ends_the_request_in_error() -> None:
    stores = _Stores()
    async with _serving(stores, refreshed_through=stores) as client:
        _ = await _signed_in(client, stores, await stores.holding())
        stores.unreachable = True

        answer = await client.get("/me")

    assert answer.status_code == 500
