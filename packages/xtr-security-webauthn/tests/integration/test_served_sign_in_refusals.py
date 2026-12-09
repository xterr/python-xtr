"""Sign-ins the check path refuses, each with the one generic answer, and what they log.

Every refusal here passes the steps before it — the options were issued, the
passkey is stored — and fails at one step of the ceremony or of its binding;
the browser is told nothing but the generic message, and the log names the
credential masked.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Final, cast

import pytest
from xtr_clock import ClockInterface, MockClock
from xtr_http_foundation import MemorySessionStorage, SessionStorageInterface
from xtr_logging.bundle import LoggingBundle
from xtr_logging_contracts import LoggerInterface

from tests.fixtures.passkey_app.config import STAFF_CHECK, STAFF_OPTIONS, TWO_FIREWALLS_ENV
from tests.support.recording_logger import RecordingLogger
from tests.support.served_passkeys import (
    CHECK,
    GENERIC,
    HANDLE,
    Stores,
    challenge_of,
    json_of,
    options,
    registered,
    serving,
    signed_in,
)
from tests.support.virtual_authenticator import Flags, VirtualAuthenticator
from xtr_security_webauthn._base64url import base64url
from xtr_security_webauthn._masked import masked
from xtr_security_webauthn.options_storage._session_items import PENDING_KEY

if TYPE_CHECKING:
    import httpx

pytestmark = pytest.mark.anyio

_SESSION_COOKIE: Final = "xtr_session"


def _refused_generically(answer: httpx.Response) -> bool:
    return answer.status_code == 401 and answer.json() == {"error": GENERIC}


async def test_an_assertion_made_for_another_relying_party_is_refused() -> None:
    stores = Stores()
    async with serving(stores) as client:
        credential = await stores.holding()
        challenge = challenge_of(await options(client))
        assertion = stores.authenticator.get(credential, challenge, rp_id="evil.test")

        answer = await client.post(CHECK, json=assertion)

    assert _refused_generically(answer)


async def test_an_assertion_run_inside_another_site_s_page_is_refused_with_no_validator() -> None:
    stores = Stores()
    async with serving(stores) as client:
        credential = await stores.holding()
        challenge = challenge_of(await options(client))
        assertion = stores.authenticator.get(
            credential, challenge, top_origin="https://embedder.test"
        )

        answer = await client.post(CHECK, json=assertion)

    assert _refused_generically(answer)


async def test_options_of_one_firewall_sign_in_on_no_other() -> None:
    stores = Stores()
    async with serving(stores, env=TWO_FIREWALLS_ENV) as client:
        credential = await stores.holding()
        crossed = await signed_in(client, stores, credential, check=STAFF_CHECK)
        challenge = challenge_of(json_of(await client.post(STAFF_OPTIONS, json={})))
        own = await client.post(STAFF_CHECK, json=stores.authenticator.get(credential, challenge))

    assert _refused_generically(crossed)
    assert own.status_code == 200, own.text


async def test_options_past_their_timeout_sign_in_no_one() -> None:
    stores = Stores()
    clock = MockClock()
    async with serving(stores, overrides={ClockInterface: clock}) as client:
        credential = await stores.holding()
        challenge = challenge_of(await options(client))
        clock.sleep(301)

        answer = await client.post(CHECK, json=stores.authenticator.get(credential, challenge))

    assert _refused_generically(answer)


async def test_a_signature_counter_that_went_backwards_is_refused() -> None:
    stores = Stores()
    async with serving(stores) as client:
        credential = await stores.holding(sign_count=5)

        answer = await signed_in(client, stores, credential)

    assert credential.sign_count == 1
    assert _refused_generically(answer)


async def test_a_passkey_whose_backup_eligibility_changed_is_refused() -> None:
    stores = Stores()
    async with serving(stores) as client:
        credential = await stores.holding(flags=Flags())

        answer = await signed_in(
            client, stores, credential, flags=Flags(backup_eligible=True, backup_state=True)
        )

    assert _refused_generically(answer)


async def test_an_assertion_replayed_into_a_session_restored_from_before_it_is_refused() -> None:
    # Not counting, so the counter cannot refuse the replay: only the record's
    # last challenge does.
    stores = Stores(VirtualAuthenticator(counting=False))
    sessions = MemorySessionStorage()
    async with serving(stores, overrides={SessionStorageInterface: sessions}) as client:
        credential = await stores.holding()
        challenge = challenge_of(await options(client))
        before_the_take = await sessions.read(client.cookies[_SESSION_COOKIE])
        assertion = stores.authenticator.get(credential, challenge)
        first = await client.post(CHECK, json=assertion)
        assert before_the_take is not None
        assert len(cast("list[object]", before_the_take[PENDING_KEY])) == 1
        _ = await sessions.write(client.cookies[_SESSION_COOKIE], before_the_take, None)

        replayed = await client.post(CHECK, json=assertion)

    assert first.status_code == 200, first.text
    assert _refused_generically(replayed)


async def test_what_a_refused_ceremony_logs_names_each_passkey_and_user_masked() -> None:
    stores = Stores()
    logger = RecordingLogger()
    async with serving(
        stores, bundles=(LoggingBundle,), overrides={LoggerInterface: logger}
    ) as client:
        credential = await stores.holding()
        challenge = challenge_of(await options(client))
        elsewhere = stores.authenticator.get(credential, challenge, origin="https://evil.test")
        refused = await client.post(CHECK, json=elsewhere)
        _ = await signed_in(client, stores, credential)
        registration, _ = await registered(client, stores, raw_id=b"\x0b" * 32)

    logged = " ".join(
        f"{message} {context!r} {' '.join(map(str, context.values()))}"
        for _, message, context in logger.records
    )
    assert _refused_generically(refused)
    assert registration.status_code == 422
    assert masked(credential.credential_id) in logged
    assert masked(b"\x0b" * 32) in logged
    for whole in (credential.credential_id, b"\x0b" * 32, HANDLE):
        assert base64url(whole) not in logged
        assert whole.hex() not in logged
