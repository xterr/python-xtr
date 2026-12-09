"""Passkeys served in a test: the stores it seeds, the application over them, its browsers.

Nothing here is a double but the authenticator: a kernel builds the container
with the passkey bundle, ``setup`` mounts the routes on a real application, and
a client drives it over ASGI, keeping the cookies a browser keeps, while a
virtual authenticator answers each ceremony as a browser's would. The stores are
the in-process ones, handed to the application so a test can seed and read them.
"""

from __future__ import annotations

from contextlib import asynccontextmanager
from typing import TYPE_CHECKING, Final, Literal, cast, final

import httpx
from fastapi import FastAPI
from xtr_dependency_injection import Kernel
from xtr_http_kernel import setup
from xtr_http_kernel.testing import override_services

from tests.support.locators import OneServiceLocator
from tests.support.records import EARLIER, a_user_entity
from tests.support.virtual_authenticator import Flags, VirtualAuthenticator, VirtualCredential
from xtr_security_webauthn._base64url import decoded_base64url
from xtr_security_webauthn._endpoint_paths import (
    REGISTRATION_OPTIONS_PATH,
    REGISTRATION_RESULT_PATH,
)
from xtr_security_webauthn.attestation_type import AttestationType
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
    from collections.abc import AsyncGenerator, Hashable, Mapping

    from xtr_dependency_injection.bundle.bundle import AnyBundle

__all__ = [
    "CHECK",
    "GENERIC",
    "HANDLE",
    "OPTIONS",
    "PASSKEY_APP",
    "Stores",
    "a_record_of",
    "allowed",
    "beside",
    "challenge_of",
    "json_of",
    "options",
    "registered",
    "serving",
    "signed_in",
]

PASSKEY_APP: Final = "tests.fixtures.passkey_app"
"""The application most served tests run: one firewall signing users in with a passkey."""

HANDLE: Final = b"\x07" * 32
"""The handle ada's passkeys are registered under."""

OPTIONS: Final = "/login/passkey/options"
"""Where the fixtures' firewalls answer the options of a sign-in."""

CHECK: Final = "/login/passkey/check"
"""Where they check the browser's answer to them."""

GENERIC: Final = "Invalid credentials."
"""The one message every refused sign-in answers with."""

_PORT: Final = 123


@final
class Stores:
    """The in-process stores the application keeps its passkeys in, held by the test."""

    def __init__(self, authenticator: VirtualAuthenticator | None = None) -> None:
        """Hold empty stores, and ``authenticator`` — a counting one by default — to answer."""
        self.records = in_memory.CredentialRecordRepository()
        self.entities = in_memory.PublicKeyCredentialUserEntityRepository()
        self.authenticator: VirtualAuthenticator = (
            authenticator if authenticator is not None else VirtualAuthenticator()
        )
        self.unreachable = False

    async def find_one_by_credential_id(self, credential_id: bytes) -> object:
        """Look a record up, as the store does — or fail, once it is made unreachable."""
        if self.unreachable:
            raise ConnectionError("The store is unreachable.")
        return await self.records.find_one_by_credential_id(credential_id)

    async def holding(
        self,
        *,
        realm: str = "default",
        flags: Flags | None = None,
        sign_count: int = 0,
        attestation_type: AttestationType = AttestationType.NONE,
        attestation_trusted: bool = False,
    ) -> VirtualCredential:
        """Register a passkey of ada's for ``realm``, as a registration would have; return it.

        The record keeps the flags the registration reported, the count it
        was stored with, how it was attested and whether that was trusted.
        """
        _, credential = self.authenticator.create(bytes(32), HANDLE, flags=flags)
        if await self.entities.find_one_by_user_handle(HANDLE) is None:
            assert await self.entities.save_user_entity(
                a_user_entity("ada", user_handle=HANDLE, realm=realm)
            )
        await self.records.save_credential_record(
            a_record_of(
                credential,
                flags=flags,
                sign_count=sign_count,
                attestation_type=attestation_type,
                attestation_trusted=attestation_trusted,
            )
        )
        return credential

    def overrides(self) -> dict[type | tuple[type, Hashable], object]:
        """Return the stores as the services the application reads them through."""
        return {
            CredentialRecordRepositoryInterface: self.records,
            in_memory.CredentialRecordRepository: self.records,
            PublicKeyCredentialUserEntityRepositoryInterface: self.entities,
            in_memory.PublicKeyCredentialUserEntityRepository: self.entities,
        }


def a_record_of(
    credential: VirtualCredential,
    *,
    flags: Flags | None = None,
    sign_count: int = 0,
    attestation_type: AttestationType = AttestationType.NONE,
    attestation_trusted: bool = False,
) -> CredentialRecord:
    """Return the record a registration of ``credential`` stores, ada's, attested as told."""
    return CredentialRecord(
        credential.credential_id,
        HANDLE,
        credential.public_key,
        created_at=EARLIER,
        sign_count=sign_count,
        attestation_type=attestation_type,
        attestation_trusted=attestation_trusted,
        backup_eligible=flags.backup_eligible if flags is not None else False,
        backup_state=flags.backup_state if flags is not None else False,
        rp_id="testserver",
    )


@asynccontextmanager
async def serving(
    stores: Stores,
    *,
    fixture: str = PASSKEY_APP,
    env: str = "test",
    environ: Mapping[str, str] | None = None,
    bundles: tuple[type[AnyBundle], ...] = (),
    overrides: Mapping[type | tuple[type, Hashable], object] | None = None,
    handed_over: bool = True,
    refreshed_through: object | None = None,
    address: str = "127.0.0.1",
) -> AsyncGenerator[httpx.AsyncClient]:
    """Serve ``fixture`` in ``env`` over ``stores``; yield a browser at ``address``.

    The kernel reads ``environ``; ``bundles`` are listed beside the passkey
    bundle, and ``overrides`` replace services beside the stores — unless
    they are not ``handed_over``, and the application keeps its passkeys
    where it is configured to. The listener ending a session whose passkey
    was removed reads the passkeys through the repository's interface;
    handed ``refreshed_through``, it reads them there, and everything else
    reads the store itself.
    """
    app = FastAPI()
    listed: dict[type[AnyBundle], Mapping[str, bool]] = {
        bundle: {"all": True} for bundle in (WebauthnBundle, *bundles)
    }
    setup(app, Kernel(fixture, env=env, debug=True, bundles=listed, environ=environ))
    replaced = stores.overrides() if handed_over else {}
    if refreshed_through is not None:
        lookups = cast("CredentialRecordRepositoryInterface", refreshed_through)
        replaced[PasskeyTokenRefreshListener] = PasskeyTokenRefreshListener(
            OneServiceLocator(lookups).as_locator()
        )
    replaced.update(overrides or {})
    with override_services(app, replaced):
        async with app.router.lifespan_context(app), _browser(app, address) as client:
            yield client


@asynccontextmanager
async def beside(
    client: httpx.AsyncClient, *, address: str | None = None
) -> AsyncGenerator[httpx.AsyncClient]:
    """Yield another browser of ``client``'s application, its cookies its own.

    At ``address`` when given; at ``client``'s otherwise.
    """
    transport = cast("httpx.ASGITransport", client._transport)
    async with _browser(transport.app, address or transport.client[0]) as other:
        yield other


@asynccontextmanager
async def _browser(app: object, address: str) -> AsyncGenerator[httpx.AsyncClient]:
    """Yield a browser of ``app`` at ``address``, which answers an error as a server does."""
    transport = httpx.ASGITransport(
        cast("FastAPI", app), raise_app_exceptions=False, client=(address, _PORT)
    )
    async with httpx.AsyncClient(transport=transport, base_url="https://testserver") as client:
        yield client


async def options(client: httpx.AsyncClient, body: object = None) -> dict[str, object]:
    """Ask for a sign-in's options with ``body`` — none names no user; return them."""
    answer = await client.post(OPTIONS, json=body if body is not None else {})
    assert answer.status_code == 200, answer.text
    return json_of(answer)


def json_of(answer: httpx.Response) -> dict[str, object]:
    """Return the JSON object ``answer`` carries."""
    return cast("dict[str, object]", answer.json())


def challenge_of(document: dict[str, object]) -> bytes:
    """Return the challenge options carry."""
    challenge = decoded_base64url(cast("str", document["challenge"]))
    assert challenge is not None
    return challenge


def allowed(document: dict[str, object]) -> list[bytes]:
    """Return the credential ids options allow."""
    listed = cast("list[dict[str, str]]", document.get("allowCredentials", []))
    return [cast("bytes", decoded_base64url(entry["id"])) for entry in listed]


async def signed_in(
    client: httpx.AsyncClient,
    stores: Stores,
    credential: VirtualCredential,
    *,
    body: object = None,
    flags: Flags | None = None,
    check: str = CHECK,
) -> httpx.Response:
    """Sign in with ``credential``, through options asked with ``body``; return the answer."""
    challenge = challenge_of(await options(client, body))
    assertion = stores.authenticator.get(credential, challenge, flags=flags)
    return await client.post(check, json=assertion)


async def registered(
    client: httpx.AsyncClient,
    stores: Stores,
    *,
    label: str = "",
    attestation: Literal["none", "self", "basic"] = "none",
    flags: Flags | None = None,
    raw_id: bytes | None = None,
    resident_key: bool | None = True,
) -> tuple[httpx.Response, VirtualCredential]:
    """Register a passkey through the routes, made as switched; return the answer and it."""
    asked = json_of(await client.post(REGISTRATION_OPTIONS_PATH, json={}))
    user = cast("dict[str, str]", asked["user"])
    document, made = stores.authenticator.create(
        challenge_of(asked),
        cast("bytes", decoded_base64url(user["id"])),
        attestation=attestation,
        flags=flags,
        raw_id=raw_id,
        resident_key=resident_key,
    )
    answer = await client.post(
        REGISTRATION_RESULT_PATH, json={"credential": document, "label": label}
    )
    return answer, made
