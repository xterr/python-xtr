"""The options of a passkey sign-in, answered on the firewall's options path."""

from __future__ import annotations

import datetime
import json
from typing import TYPE_CHECKING, cast, final

import pytest
from xtr_clock import MockClock
from xtr_http_foundation import MemorySessionStorage, Session
from xtr_http_kernel import RequestEvent
from xtr_http_kernel.bridge import Response, ResponseFactory, StarletteHttpFactory
from xtr_http_message import ServerRequest
from xtr_rate_limiter import InMemoryStorage, LimiterConfig, RateLimiterFactory
from xtr_security_http import HttpUtils

from tests.support.announcements import Announcements
from tests.support.locators import KeyedServiceLocator, OneServiceLocator
from tests.support.records import CREDENTIAL_ID, a_credential_record, a_user_entity
from tests.support.sessions import a_state_bag, in_a_session
from xtr_security_webauthn._base64url import base64url, decoded_base64url
from xtr_security_webauthn._options_limiter import OptionsLimiter
from xtr_security_webauthn.fake_credential.simple_fake_credential_generator import (
    SimpleFakeCredentialGenerator,
)
from xtr_security_webauthn.firewall._offered_credentials import OfferedCredentials
from xtr_security_webauthn.firewall.assertion_options_listener import AssertionOptionsListener
from xtr_security_webauthn.options.public_key_credential_request_options_factory import (
    PublicKeyCredentialRequestOptionsFactory,
)
from xtr_security_webauthn.options.request_profile_config import RequestProfileConfig
from xtr_security_webauthn.options_storage.session_options_storage import SessionOptionsStorage
from xtr_security_webauthn.public_key_credential_hint import PublicKeyCredentialHint
from xtr_security_webauthn.repository import in_memory
from xtr_security_webauthn.user_verification_requirement import UserVerificationRequirement

if TYPE_CHECKING:
    from xtr_security_webauthn.fake_credential.fake_credential_generator_interface import (
        FakeCredentialGeneratorInterface,
    )
    from xtr_security_webauthn.options_storage.options_item import OptionsItem
    from xtr_security_webauthn.options_storage.options_storage_interface import (
        OptionsStorageInterface,
    )
    from xtr_security_webauthn.repository.credential_record_repository_interface import (
        CredentialRecordRepositoryInterface,
    )
    from xtr_security_webauthn.repository.public_key_credential_user_entity_repository_interface import (  # noqa: E501 -- a module path cannot wrap
        PublicKeyCredentialUserEntityRepositoryInterface,
    )

pytestmark = pytest.mark.anyio

_NOW = datetime.datetime(2026, 3, 1, 12, tzinfo=datetime.UTC)
_OPTIONS = "https://testserver/login/passkey/options"
_SECRET = "a-decoy-secret-long-enough-for-an-hmac-key-0123456789"
_PROFILE = RequestProfileConfig(timeout=120_000, hints=(PublicKeyCredentialHint.CLIENT_DEVICE,))


@final
class _Lowercase:
    """The identifier rule of a user provider folding case."""

    def normalize(self, identifier: str) -> str:
        return identifier.strip().lower()


@final
class _Bench:
    """The stores, a session, and the listener over them."""

    def __init__(self, *, limit: int = 60) -> None:
        self.entities = in_memory.PublicKeyCredentialUserEntityRepository()
        self.records = in_memory.CredentialRecordRepository()
        self.session = Session(MemorySessionStorage())
        self.storage = SessionOptionsStorage(MockClock(_NOW))
        clock = MockClock(_NOW)
        self.limiter = OptionsLimiter(
            RateLimiterFactory(
                "main#webauthn_options",
                LimiterConfig("fixed_window", limit=limit, interval="1 minute"),
                InMemoryStorage(clock),
                clock=clock,
            ),
            "a-throttling-secret-long-enough-0123456789",
            firewall_name="main",
            clock=clock,
        )

    def listener(
        self,
        *,
        throttled: bool = True,
        normalized: bool = False,
        user_verification: UserVerificationRequirement | None = None,
    ) -> AssertionOptionsListener:
        entities: PublicKeyCredentialUserEntityRepositoryInterface = self.entities
        records: CredentialRecordRepositoryInterface = self.records
        fake: FakeCredentialGeneratorInterface = SimpleFakeCredentialGenerator(_SECRET)
        storage: OptionsStorageInterface = self.storage
        factory = PublicKeyCredentialRequestOptionsFactory(
            "testserver", Announcements().dispatcher, {"default": _PROFILE}
        )
        return AssertionOptionsListener(
            HttpUtils(ResponseFactory()),
            StarletteHttpFactory(),
            ResponseFactory(),
            OneServiceLocator(factory).as_locator(),
            OneServiceLocator(storage).as_locator(),
            OfferedCredentials(
                OneServiceLocator(entities).as_locator(),
                OneServiceLocator(records).as_locator(),
                OneServiceLocator(fake).as_locator(),
            ),
            KeyedServiceLocator({"main": self.limiter}).as_locator(),
            firewall_name="main",
            options_path="/login/passkey/options",
            realm="default",
            request_profile="default",
            user_verification=user_verification,
            identifier_normalizer=_Lowercase() if normalized else None,
            options_limiter="main" if throttled else None,
            clock=MockClock(_NOW),
        )

    async def ask(
        self,
        listener: AssertionOptionsListener,
        body: object = None,
        *,
        media_type: str = "application/json",
        raw: bytes | None = None,
        address: str = "203.0.113.7",
    ) -> RequestEvent:
        content = raw if raw is not None else json.dumps(body if body is not None else {}).encode()
        request = ServerRequest(
            "POST",
            _OPTIONS,
            {"Content-Type": media_type},
            content,
            server_params={"client": (address, 4711)},
        )
        event = RequestEvent(request, a_state_bag(self.session))
        await listener.authenticate(event)
        return event

    async def waiting(self, challenge: object) -> OptionsItem | None:
        assert isinstance(challenge, str)
        decoded = decoded_base64url(challenge)
        assert decoded is not None
        return await self.storage.take(in_a_session(self.session), decoded)


async def _answer(event: RequestEvent) -> tuple[int, dict[str, object], Response]:
    response = event.response
    assert isinstance(response, Response)
    document = cast("object", json.loads(await response.get_body().get_contents()))
    assert isinstance(document, dict)
    return response.get_status_code(), cast("dict[str, object]", document), response


def _ids(document: dict[str, object]) -> list[object]:
    allowed = document.get("allowCredentials", [])
    assert isinstance(allowed, list)
    return [cast("dict[str, object]", entry)["id"] for entry in cast("list[object]", allowed)]


def _entry_keys(document: dict[str, object]) -> set[tuple[str, ...]]:
    allowed = cast("list[dict[str, object]]", document.get("allowCredentials", []))
    return {tuple(sorted(entry)) for entry in allowed}


async def _with_passkeys(bench: _Bench) -> None:
    assert await bench.entities.save_user_entity(a_user_entity())
    await bench.records.save_credential_record(a_credential_record())


# Which requests it answers


async def test_it_answers_a_post_to_its_path_alone() -> None:
    listener = _Bench().listener()

    assert await listener.supports(ServerRequest("POST", _OPTIONS))
    assert not await listener.supports(ServerRequest("GET", _OPTIONS))
    assert not await listener.supports(ServerRequest("POST", "https://testserver/login"))


def test_it_runs_at_the_chain_default_before_the_access_rules() -> None:
    assert AssertionOptionsListener.get_priority() == 0


@pytest.mark.parametrize(
    ("media_type", "raw"),
    [
        ("text/plain", b"{}"),
        ("application/x-www-form-urlencoded", b"username=ada"),
        ("application/json", b"not json"),
        ("application/json", b"[]"),
        ("application/json", b'{"username": 7}'),
        ("application/json", b'{"username": ""}'),
    ],
)
async def test_a_body_that_is_no_json_object_naming_a_username_is_refused(
    media_type: str, raw: bytes
) -> None:
    bench = _Bench()

    status, document, _ = await _answer(
        await bench.ask(bench.listener(), media_type=media_type, raw=raw)
    )

    assert status == 400
    assert document["error"] == "invalid_request"
    assert not await bench.session.has("_webauthn_options")


async def test_a_body_over_64_kib_is_refused_before_it_is_parsed() -> None:
    bench = _Bench()
    raw = b'{"username": "' + b"x" * (64 * 1024) + b'"}'

    status, document, _ = await _answer(
        await bench.ask(bench.listener(), media_type="application/json", raw=raw)
    )

    assert status == 400
    assert document["error"] == "invalid_request"
    assert not await bench.session.has("_webauthn_options")


# Usernameless


async def test_a_usernameless_sign_in_offers_any_passkey_and_keeps_its_options() -> None:
    bench = _Bench()

    status, document, response = await _answer(await bench.ask(bench.listener()))

    assert status == 200
    assert "allowCredentials" not in document or document["allowCredentials"] == []
    assert document["rpId"] == "testserver"
    assert document["timeout"] == 120_000
    assert document["hints"] == ["client-device"]
    assert "no-store" in response.get_header_line("cache-control")
    item = await bench.waiting(document["challenge"])
    assert item is not None
    assert item.scope == "firewall:main:login"
    assert item.user_entity is None
    assert item.expires_at == _NOW + datetime.timedelta(milliseconds=120_000)


async def test_a_firewall_asking_user_verification_writes_it_over_the_profile() -> None:
    bench = _Bench()
    listener = bench.listener(user_verification=UserVerificationRequirement.REQUIRED)

    _, document, _ = await _answer(await bench.ask(listener))

    assert document["userVerification"] == "required"


# Username-first


async def test_a_user_holding_passkeys_is_offered_them_and_the_options_are_theirs() -> None:
    bench = _Bench()
    await _with_passkeys(bench)

    _, document, _ = await _answer(await bench.ask(bench.listener(), {"username": "ada"}))

    assert _ids(document) == [base64url(CREDENTIAL_ID)]
    item = await bench.waiting(document["challenge"])
    assert item is not None
    assert item.user_entity is not None
    assert item.user_entity.get_user_handle() == a_user_entity().get_user_handle()
    assert item.user_entity.get_user_identifier() == "ada"


async def test_every_user_holding_no_passkey_here_gets_the_same_shape_and_keeps_options() -> None:
    bench = _Bench()
    await _with_passkeys(bench)
    assert await bench.entities.save_user_entity(a_user_entity("grace", user_handle=b"\x05" * 32))
    listener = bench.listener()

    held = (await _answer(await bench.ask(listener, {"username": "ada"})))[1]
    answers = [
        (await _answer(await bench.ask(listener, {"username": name})))[1]
        for name in ("nobody", "password-only", "grace")
    ]

    for answer in answers:
        assert sorted(answer) == sorted(held)
        assert _entry_keys(answer) == _entry_keys(held) == {("id", "transports", "type")}
        assert _ids(answer)
        assert base64url(CREDENTIAL_ID) not in _ids(answer)
        item = await bench.waiting(answer["challenge"])
        assert item is not None
        assert item.user_entity is None


async def test_decoys_are_stable_per_username() -> None:
    bench = _Bench()
    listener = bench.listener()

    first = (await _answer(await bench.ask(listener, {"username": "nobody"})))[1]
    again = (await _answer(await bench.ask(listener, {"username": "nobody"})))[1]

    assert _ids(first) == _ids(again)
    assert first["challenge"] != again["challenge"]


async def test_the_identifier_rule_applies_to_the_lookup_and_to_the_decoys() -> None:
    bench = _Bench()
    await _with_passkeys(bench)
    listener = bench.listener(normalized=True)

    held = (await _answer(await bench.ask(listener, {"username": " ADA "})))[1]
    shouted = (await _answer(await bench.ask(listener, {"username": "NOBODY"})))[1]
    quiet = (await _answer(await bench.ask(listener, {"username": "nobody"})))[1]

    assert _ids(held) == [base64url(CREDENTIAL_ID)]
    assert _ids(shouted) == _ids(quiet)


# Throttling


async def test_a_client_past_the_limit_is_told_how_long_to_wait_and_keeps_nothing() -> None:
    bench = _Bench(limit=1)
    listener = bench.listener()
    _ = await bench.ask(listener)
    pending = await bench.session.get("_webauthn_options")

    status, document, response = await _answer(await bench.ask(listener))

    assert status == 429
    assert document["error"] == "too_many_requests"
    retry_after = document["retry_after"]
    assert isinstance(retry_after, int)
    assert 0 < retry_after <= 60
    assert response.get_header_line("retry-after") == str(retry_after)
    assert "no-store" in response.get_header_line("cache-control")
    assert await bench.session.get("_webauthn_options") == pending


async def test_ipv6_neighbours_in_one_64_share_the_count() -> None:
    bench = _Bench(limit=1)
    listener = bench.listener()
    _ = await bench.ask(listener, address="2001:db8:1:2::1")

    status, _, _ = await _answer(await bench.ask(listener, address="2001:db8:1:2::9"))

    assert status == 429


async def test_a_firewall_counting_nothing_answers_every_request() -> None:
    bench = _Bench(limit=1)
    listener = bench.listener(throttled=False)

    statuses = [(await _answer(await bench.ask(listener)))[0] for _ in range(3)]

    assert statuses == [200, 200, 200]
