"""Passkeys served end to end: a browser signing in, registering and managing its passkeys.

The application, its stores and the browsers driving it are
:mod:`tests.support.served_passkeys`'s; a virtual authenticator answers each
ceremony as a browser's would.
"""

from __future__ import annotations

import asyncio
from typing import cast

import pytest

from tests.fixtures.refused_passkeys.config import (
    DECOY_SECRET_VARIABLE,
    ENV_SECRETS_ENV,
    THROTTLING_SECRET_VARIABLE,
)
from tests.support.records import a_user_entity
from tests.support.served_passkeys import (
    CHECK,
    GENERIC,
    HANDLE,
    OPTIONS,
    Stores,
    allowed,
    beside,
    challenge_of,
    json_of,
    options,
    registered,
    serving,
    signed_in,
)
from tests.support.virtual_authenticator import Flags
from xtr_security_webauthn._base64url import base64url, decoded_base64url
from xtr_security_webauthn.fake_credential.fake_credential_generator_interface import (
    FakeCredentialGeneratorInterface,
)
from xtr_security_webauthn.fake_credential.simple_fake_credential_generator import (
    SimpleFakeCredentialGenerator,
)
from xtr_security_webauthn.model.credential_record import CredentialRecord

pytestmark = pytest.mark.anyio


# Signing in


async def test_a_usernameless_sign_in_ends_in_the_ordinary_token_with_what_it_proved() -> None:
    stores = Stores()
    async with serving(stores) as client:
        credential = await stores.holding()

        answer = await signed_in(client, stores, credential, flags=Flags())
        me = json_of(await client.get("/me"))

    assert answer.status_code == 200, answer.text
    assert json_of(answer)["status"] == "signed_in"
    assert me["user"] == "ada"
    assert me["token"] == "PostAuthenticationToken"
    attributes = cast("dict[str, object]", me["attributes"])
    assert attributes["webauthn_credential_id"] == base64url(credential.credential_id)
    assert me["proofs"] == ["mfa", "pop", "user"]


async def test_a_presence_only_synced_passkey_proves_swk_and_no_second_factor() -> None:
    stores = Stores()
    async with serving(stores) as client:
        synced = Flags(user_verified=False, backup_eligible=True, backup_state=True)
        credential = await stores.holding(flags=synced)

        _ = await signed_in(client, stores, credential, flags=synced)
        me = json_of(await client.get("/me"))

    assert me["proofs"] == ["swk", "user"]


async def test_the_options_are_never_cached_and_carry_their_timeout() -> None:
    async with serving(Stores()) as client:
        answer = await client.post(OPTIONS, json={})

    assert "no-store" in answer.headers["cache-control"]
    assert answer.json()["timeout"] == 300_000


async def test_a_body_no_script_sent_is_refused_on_both_paths() -> None:
    async with serving(Stores()) as client:
        asked = await client.post(OPTIONS, content=b"{}", headers={"content-type": "text/plain"})
        check = await client.post(CHECK, content=b"{}", headers={"content-type": "text/plain"})

    assert asked.status_code == 400
    assert check.status_code == 401
    assert check.json() == {"error": GENERIC}


async def test_users_holding_no_passkey_here_are_answered_alike() -> None:
    stores = Stores()
    async with serving(stores) as client:
        _ = await stores.holding()
        assert await stores.entities.save_user_entity(
            a_user_entity("grace", user_handle=b"\x05" * 32)
        )

        held = await options(client, {"username": "ada"})
        others = [await options(client, {"username": name}) for name in ("nobody", "grace")]

    for other in others:
        assert sorted(other) == sorted(held)
        assert allowed(other)


async def test_a_missing_decoy_secret_fails_a_username_first_options_request_alike() -> None:
    stores = Stores()
    async with serving(
        stores, overrides={FakeCredentialGeneratorInterface: SimpleFakeCredentialGenerator(None)}
    ) as client:
        _ = await stores.holding()

        holding = await client.post(OPTIONS, json={"username": "ada"})
        holding_none = await client.post(OPTIONS, json={"username": "nobody"})

    assert holding.status_code >= 500
    assert holding_none.status_code >= 500
    assert holding.status_code == holding_none.status_code


async def test_a_decoy_posted_against_a_usernameless_sign_in_is_refused_generically() -> None:
    stores = Stores()
    async with serving(stores) as client:
        decoy = allowed(await options(client, {"username": "nobody"}))[0]
        _, forged = stores.authenticator.create(bytes(32), HANDLE, credential_id=decoy)

        answer = await signed_in(client, stores, forged)

    assert answer.status_code == 401
    assert answer.json() == {"error": GENERIC}


async def test_an_unknown_passkey_in_a_usernameless_sign_in_is_named_back() -> None:
    stores = Stores()
    async with serving(stores) as client:
        _, unknown = stores.authenticator.create(bytes(32), HANDLE)

        answer = await signed_in(client, stores, unknown)

    assert answer.status_code == 401
    assert answer.json() == {
        "error": "unknown_credential",
        "credential_id": base64url(unknown.credential_id),
    }


async def test_a_passkey_of_another_realm_is_refused_generically() -> None:
    stores = Stores()
    async with serving(stores) as client:
        credential = await stores.holding(realm="staff")

        answer = await signed_in(client, stores, credential)

    assert answer.status_code == 401
    assert answer.json() == {"error": GENERIC}


async def test_an_assertion_replayed_is_refused() -> None:
    stores = Stores()
    async with serving(stores) as client:
        credential = await stores.holding()
        challenge = challenge_of(await options(client))
        assertion = stores.authenticator.get(credential, challenge)

        first = await client.post(CHECK, json=assertion)
        again = await client.post(CHECK, json=assertion)

    assert first.status_code == 200
    assert again.status_code == 401


async def test_an_assertion_from_another_origin_is_refused_whatever_the_host() -> None:
    stores = Stores()
    async with serving(stores) as client:
        credential = await stores.holding()
        challenge = challenge_of(await options(client))
        assertion = stores.authenticator.get(credential, challenge, origin="https://evil.test")

        answer = await client.post(CHECK, json=assertion, headers={"host": "evil.test"})

    assert answer.status_code == 401
    assert answer.json() == {"error": GENERIC}


async def test_a_request_needing_a_sign_in_is_answered_401_in_json() -> None:
    async with serving(Stores()) as client:
        answer = await client.get("/me")

    assert answer.status_code == 401
    assert answer.json() == {"error": "authentication_required"}


# Managing passkeys


async def test_a_signed_in_user_registers_lists_renames_and_removes_a_passkey() -> None:
    stores = Stores()
    async with serving(stores) as client:
        first = await stores.holding()
        _ = await signed_in(client, stores, first)

        added_answer, _ = await registered(client, stores, label="Laptop")
        added = cast("dict[str, object]", json_of(added_answer)["passkey"])["id"]
        renamed = await client.post(
            "/account/passkeys/rename", json={"credential_id": added, "label": "Phone"}
        )
        listed = json_of(await client.get("/account/passkeys/list"))
        removed = await client.post("/account/passkeys/remove", json={"credential_id": added})
        last = await client.post(
            "/account/passkeys/remove",
            json={"credential_id": base64url(first.credential_id)},
        )
        after = json_of(await client.get("/account/passkeys/list"))

    assert added_answer.status_code == 201, added_answer.text
    assert "no-store" in added_answer.headers["cache-control"]
    assert renamed.json() == {"status": "renamed"}
    passkeys = cast("list[dict[str, object]]", listed["passkeys"])
    assert [entry["label"] for entry in passkeys] == ["", "Phone"]
    assert removed.json() == {"status": "removed", "last_passkey": False}
    assert (last.status_code, last.json()["error"]) == (409, "last_sign_in_method")
    signal = cast("dict[str, object]", after["signal"])
    assert signal["all_accepted_credential_ids"] == [base64url(first.credential_id)]


async def test_a_change_no_script_sent_is_refused() -> None:
    stores = Stores()
    async with serving(stores) as client:
        _ = await signed_in(client, stores, await stores.holding())

        answer = await client.post(
            "/account/passkeys/options", content=b"{}", headers={"content-type": "text/plain"}
        )

    assert (answer.status_code, answer.json()["error"]) == (403, "invalid_csrf_token")


async def test_an_anonymous_request_to_the_routes_is_denied() -> None:
    async with serving(Stores()) as client:
        answer = await client.get("/account/passkeys/list")

    assert answer.status_code == 401


async def test_another_user_s_passkey_is_not_found() -> None:
    stores = Stores()
    async with serving(stores) as client:
        _ = await signed_in(client, stores, await stores.holding())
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
    stores = Stores()
    async with serving(stores) as browser, beside(browser) as other:
        kept = await stores.holding()
        removed = await stores.holding()
        _ = await signed_in(browser, stores, kept)
        _ = await signed_in(other, stores, removed)

        answer = await browser.post(
            "/account/passkeys/remove", json={"credential_id": base64url(removed.credential_id)}
        )
        mine = await browser.get("/me")
        theirs = await other.get("/me")

    assert answer.json() == {"status": "removed", "last_passkey": False}
    assert mine.status_code == 200
    assert theirs.status_code == 401


async def test_two_submissions_of_one_assertion_sign_in_once() -> None:
    stores = Stores()
    async with serving(stores) as client:
        credential = await stores.holding()
        challenge = challenge_of(await options(client))
        assertion = stores.authenticator.get(credential, challenge)

        answers = await asyncio.gather(
            client.post(CHECK, json=assertion), client.post(CHECK, json=assertion)
        )

    assert sorted(answer.status_code for answer in answers) == [200, 401]


async def test_two_submissions_of_one_registration_store_one_passkey() -> None:
    stores = Stores()
    async with serving(stores) as client:
        _ = await signed_in(client, stores, await stores.holding())
        asked = json_of(await client.post("/account/passkeys/options", json={}))
        user = cast("dict[str, str]", asked["user"])
        document, made = stores.authenticator.create(
            challenge_of(asked), cast("bytes", decoded_base64url(user["id"]))
        )

        answers = await asyncio.gather(
            client.post("/account/passkeys/register", json={"credential": document}),
            client.post("/account/passkeys/register", json={"credential": document}),
        )
        held = await stores.records.find_all_for_user_entity(a_user_entity(user_handle=HANDLE))

    first, second = sorted(answer.status_code for answer in answers)
    assert first == 201
    assert second in {409, 422}
    assert [record.get_credential_id() for record in held].count(made.credential_id) == 1


async def test_a_store_failing_while_a_session_is_refreshed_ends_the_request_in_error() -> None:
    stores = Stores()
    async with serving(stores, refreshed_through=stores) as client:
        _ = await signed_in(client, stores, await stores.holding())
        stores.unreachable = True

        answer = await client.get("/me")

    assert answer.status_code == 500


async def test_one_secret_from_two_env_variables_is_refused_at_first_use() -> None:
    stores = Stores()
    shared = "a-secret-long-enough-for-an-hmac-key-0123456789"
    async with serving(
        stores,
        fixture="tests.fixtures.refused_passkeys",
        env=ENV_SECRETS_ENV,
        environ={THROTTLING_SECRET_VARIABLE: shared, DECOY_SECRET_VARIABLE: shared},
    ) as client:
        answer = await client.post(OPTIONS, json={})

    assert answer.status_code >= 500


async def test_a_short_throttling_secret_from_the_environment_is_refused_at_first_use() -> None:
    stores = Stores()
    async with serving(
        stores,
        fixture="tests.fixtures.refused_passkeys",
        env=ENV_SECRETS_ENV,
        environ={
            THROTTLING_SECRET_VARIABLE: "short",
            DECOY_SECRET_VARIABLE: "a-decoy-secret-long-enough-for-an-hmac-key-0123",
        },
    ) as client:
        answer = await client.post(OPTIONS, json={})

    assert answer.status_code >= 500
