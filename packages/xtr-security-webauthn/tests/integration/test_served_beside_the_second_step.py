"""Passkeys beside the second step, served: what a passkey proves is weighed by the step.

A passkey is a first factor here. One that verified its user proved several
factors at once (``mfa``), so the step skips it and it counts as the second
factor wherever factors change; one its user only touched owes the step, and
proves, with the code, a key held, a present user and a one-time code. A
sign-in that proved no second factor changes no passkey of a user holding one in
the realm — even on a firewall running no step. And every passkey added or
removed is mailed where the user confirmed an address.
"""

from __future__ import annotations

from contextlib import asynccontextmanager
from typing import TYPE_CHECKING, Final, cast

import pytest
from xtr_mailer.bundle import MailerBundle
from xtr_mailer.event import MessageEvents
from xtr_mime import Email
from xtr_security_two_factor import (
    EmailCredentialRepositoryInterface,
    TotpCredentialRepositoryInterface,
)
from xtr_security_two_factor.bundle import TwoFactorBundle
from xtr_security_two_factor.repository import in_memory as second_factors

from tests.fixtures.passkeys_beside_the_step.config import (
    NOTIFIED_ENV,
    OTHER,
    OTHER_SERVES_PASSKEYS_ENV,
    PASSWORD,
    WHITELISTED_ENV,
)
from tests.fixtures.passkeys_beside_the_step.listeners import SentMail
from tests.support.second_factors import ADDRESS, code_now, holding_an_address, holding_an_app
from tests.support.served_passkeys import Stores, json_of, registered, serving, signed_in
from tests.support.virtual_authenticator import Flags
from xtr_security_webauthn._base64url import base64url
from xtr_security_webauthn._endpoint_paths import (
    REGISTRATION_OPTIONS_PATH,
    REMOVE_PATH,
    RENAME_PATH,
)

if TYPE_CHECKING:
    from collections.abc import AsyncGenerator, Hashable

    import httpx

pytestmark = pytest.mark.anyio

_FIXTURE: Final = "tests.fixtures.passkeys_beside_the_step"
_PRESENCE_ONLY: Final = Flags(user_verified=False)
_TOTP_REMOVE: Final = "/account/two-factor/totp/remove"


@asynccontextmanager
async def _served(
    stores: Stores,
    *,
    env: str = "test",
    replaced: dict[type | tuple[type, Hashable], object] | None = None,
) -> AsyncGenerator[httpx.AsyncClient]:
    bundles = (TwoFactorBundle, MailerBundle) if env == NOTIFIED_ENV else (TwoFactorBundle,)
    async with serving(
        stores, fixture=_FIXTURE, env=env, bundles=bundles, overrides=replaced
    ) as client:
        yield client


async def _holding_an_app() -> tuple[dict[type | tuple[type, Hashable], object], bytes]:
    apps, secret = await holding_an_app()
    return {
        TotpCredentialRepositoryInterface: apps,
        second_factors.TotpCredentialRepository: apps,
    }, secret


async def _with_a_password(client: httpx.AsyncClient, prefix: str = "") -> httpx.Response:
    return await client.post(
        f"{prefix}/login_check", data={"_username": "ada", "_password": PASSWORD}
    )


def _proved(me: httpx.Response) -> tuple[object, object]:
    document = json_of(me)
    return document["token"], document["proofs"]


async def test_a_passkey_that_verified_its_user_skips_the_step() -> None:
    stores = Stores()
    apps, _ = await _holding_an_app()
    async with _served(stores, replaced=apps) as client:
        answer = await signed_in(client, stores, await stores.holding())

        me = await client.get("/me")

    assert answer.status_code == 200, answer.text
    assert _proved(me) == ("PostAuthenticationToken", ["mfa", "pop", "user"])


async def test_a_passkey_its_user_only_touched_owes_the_step_and_keeps_what_it_proved() -> None:
    stores = Stores()
    apps, secret = await _holding_an_app()
    async with _served(stores, replaced=apps) as client:
        credential = await stores.holding()
        _ = await signed_in(client, stores, credential, flags=_PRESENCE_ONLY)
        pending = await client.get("/me")

        finished = await client.post("/2fa_check", data={"_auth_code": code_now(secret)})
        me = await client.get("/me")

    assert pending.status_code == 401, pending.text
    assert finished.status_code == 200, finished.text
    assert _proved(me) == ("PostAuthenticationToken", ["otp", "pop", "user"])
    attributes = cast("dict[str, object]", json_of(me)["attributes"])
    assert attributes["webauthn_credential_id"] == base64url(credential.credential_id)
    assert attributes["webauthn_user_verified"] is False


async def test_a_passkey_that_verified_its_user_changes_the_app_beside_it() -> None:
    stores = Stores()
    apps, _ = await _holding_an_app()
    async with _served(stores, replaced=apps) as client:
        _ = await signed_in(client, stores, await stores.holding())

        answer = await client.post(_TOTP_REMOVE, json={})

    assert answer.status_code == 200, answer.text
    assert answer.json() == {"status": "removed"}


async def test_a_password_sign_in_that_skipped_the_step_changes_no_passkey() -> None:
    stores = Stores()
    apps, _ = await _holding_an_app()
    async with _served(stores, env=WHITELISTED_ENV, replaced=apps) as client:
        _ = await _with_a_password(client)

        answer = await client.post(REGISTRATION_OPTIONS_PATH, json={})

    assert (answer.status_code, json_of(answer)["error"]) == (403, "second_factor_required")


async def test_a_passkey_its_user_only_touched_completed_by_the_app_manages_passkeys() -> None:
    stores = Stores()
    apps, secret = await _holding_an_app()
    async with _served(stores, replaced=apps) as client:
        _ = await signed_in(client, stores, await stores.holding(), flags=_PRESENCE_ONLY)
        _ = await client.post("/2fa_check", data={"_auth_code": code_now(secret)})

        answer = await client.post(REGISTRATION_OPTIONS_PATH, json={})

    assert answer.status_code == 200, answer.text


async def test_a_sign_in_owing_its_step_is_no_verified_user() -> None:
    stores = Stores()
    apps, secret = await _holding_an_app()
    async with _served(stores, replaced=apps) as client:
        _ = await signed_in(client, stores, await stores.holding(), flags=_PRESENCE_ONLY)

        pending = await client.get("/verified")
        _ = await client.post("/2fa_check", data={"_auth_code": code_now(secret)})
        finished = await client.get("/verified")

    assert pending.status_code == 401
    assert finished.status_code == 403


async def test_a_passkey_added_or_removed_is_mailed_to_the_user_and_a_rename_is_not() -> None:
    stores = Stores()
    sent = SentMail()
    addresses = await holding_an_address()
    replaced: dict[type | tuple[type, Hashable], object] = {
        EmailCredentialRepositoryInterface: addresses,
        second_factors.EmailCredentialRepository: addresses,
        SentMail: sent,
    }
    async with _served(stores, env=NOTIFIED_ENV, replaced=replaced) as client:
        _ = await signed_in(client, stores, await stores.holding())
        answer, made = await registered(client, stores)
        added = _recipients(sent)
        encoded = base64url(made.credential_id)
        _ = await client.post(RENAME_PATH, json={"credential_id": encoded, "label": "Phone"})
        renamed = _recipients(sent)

        _ = await client.post(REMOVE_PATH, json={"credential_id": encoded})

    assert answer.status_code == 201, answer.text
    assert added == renamed == [ADDRESS]
    assert _recipients(sent) == [ADDRESS, ADDRESS]


def _recipients(sent: SentMail) -> list[str]:
    events = MessageEvents()
    for event in sent.events:
        events.add(event)
    return [
        address.get_address()
        for message in events.get_messages()
        for address in cast("Email", message).get_to()
    ]


async def test_a_password_session_where_no_step_runs_adds_no_passkey_for_an_app_holder() -> None:
    stores = Stores()
    apps, _ = await _holding_an_app()
    async with _served(stores, env=OTHER_SERVES_PASSKEYS_ENV, replaced=apps) as client:
        signed = await _with_a_password(client, OTHER)

        answer = await client.post(REGISTRATION_OPTIONS_PATH, json={})

    assert signed.status_code == 302, signed.text
    assert (answer.status_code, json_of(answer)["error"]) == (403, "second_factor_required")
