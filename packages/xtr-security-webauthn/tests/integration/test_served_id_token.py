"""What an ID token states of a passkey sign-in, served through the authorization endpoint.

The ``amr`` claim lists, sorted, the methods the sign-in proved, and ``mfa``
beside them only where they prove factors of two kinds or a method said it
proved several. A passkey that verified its user says so (``mfa``) beside the
key it proved — software (``swk``) when synced, possession (``pop``) when
device-bound, hardware (``hwk``) when a trusted attestation showed it — and
the present user (``user``). One its user only touched, completed by an
authenticator app's code, proved a key and a code — both possession — and a
present user, which is no factor: no ``mfa``.
"""

from __future__ import annotations

import base64
import hashlib
import json
from typing import TYPE_CHECKING, Final, cast
from urllib.parse import parse_qsl, urlsplit

import pytest
from xtr_security_oauth2_server.bundle import OAuth2ServerBundle
from xtr_security_openid_connect_server.bundle import OpenIdConnectServerBundle
from xtr_security_two_factor import TotpCredentialRepositoryInterface
from xtr_security_two_factor.bundle import TwoFactorBundle
from xtr_security_two_factor.repository import in_memory as second_factors

from tests.fixtures.passkey_authorization_server.services import CLIENT_ID, REDIRECT_URI
from tests.support.second_factors import code_now, holding_an_app
from tests.support.served_passkeys import Stores, beside, serving, signed_in
from tests.support.virtual_authenticator import Flags
from xtr_security_webauthn.attestation_type import AttestationType

if TYPE_CHECKING:
    from collections.abc import Hashable, Mapping

    import httpx

pytestmark = pytest.mark.anyio

_FIXTURE: Final = "tests.fixtures.passkey_authorization_server"
_VERIFIER: Final = "a-code-verifier-long-enough-for-the-standard"
_BUNDLES: Final = (TwoFactorBundle, OAuth2ServerBundle, OpenIdConnectServerBundle)
_SYNCED: Final = Flags(backup_eligible=True, backup_state=True)


async def _authorized(browser: httpx.AsyncClient) -> str:
    """Ask for a code and an ID token as the client; return the code sent back."""
    challenge = base64.urlsafe_b64encode(hashlib.sha256(_VERIFIER.encode()).digest())
    answered = await browser.get(
        "/authorize",
        params={
            "response_type": "code",
            "client_id": CLIENT_ID,
            "redirect_uri": REDIRECT_URI,
            "scope": "openid read",
            "state": "af0ifjsldkj",
            "code_challenge": challenge.rstrip(b"=").decode("ascii"),
            "code_challenge_method": "S256",
        },
    )
    assert answered.status_code == 302, answered.text
    return dict(parse_qsl(urlsplit(answered.headers["location"]).query))["code"]


async def _claims(browser: httpx.AsyncClient) -> Mapping[str, object]:
    """Redeem the code the signed-in browser is given, as the client; return the ID token's."""
    code = await _authorized(browser)
    async with beside(browser) as client:
        redeemed = await client.post(
            "/token",
            data={
                "grant_type": "authorization_code",
                "client_id": CLIENT_ID,
                "redirect_uri": REDIRECT_URI,
                "code": code,
                "code_verifier": _VERIFIER,
            },
        )
    assert redeemed.status_code == 200, redeemed.text
    payload = cast("dict[str, str]", redeemed.json())["id_token"].split(".")[1]
    return cast(
        "Mapping[str, object]",
        json.loads(base64.urlsafe_b64decode(payload + "=" * (-len(payload) % 4))),
    )


async def _holding_an_app() -> tuple[dict[type | tuple[type, Hashable], object], bytes]:
    apps, secret = await holding_an_app()
    return {
        TotpCredentialRepositoryInterface: apps,
        second_factors.TotpCredentialRepository: apps,
    }, secret


@pytest.mark.parametrize(
    ("flags", "attestation_type", "trusted", "amr"),
    [
        (_SYNCED, AttestationType.NONE, False, ["mfa", "swk", "user"]),
        (Flags(), AttestationType.NONE, False, ["mfa", "pop", "user"]),
        (Flags(), AttestationType.BASIC, True, ["hwk", "mfa", "user"]),
    ],
)
async def test_a_passkey_that_verified_its_user_is_stated_by_the_key_and_mfa(
    flags: Flags, attestation_type: AttestationType, trusted: bool, amr: list[str]
) -> None:
    stores = Stores()
    apps, _ = await _holding_an_app()
    async with serving(stores, fixture=_FIXTURE, bundles=_BUNDLES, overrides=apps) as browser:
        credential = await stores.holding(
            flags=flags, attestation_type=attestation_type, attestation_trusted=trusted
        )
        signed = await signed_in(browser, stores, credential, flags=flags)

        claims = await _claims(browser)

    assert signed.status_code == 200, signed.text
    assert claims["amr"] == amr


async def test_a_passkey_its_user_only_touched_completed_by_an_app_states_no_mfa() -> None:
    stores = Stores()
    apps, secret = await _holding_an_app()
    async with serving(stores, fixture=_FIXTURE, bundles=_BUNDLES, overrides=apps) as browser:
        touched = Flags(user_verified=False)
        _ = await signed_in(browser, stores, await stores.holding(), flags=touched)
        finished = await browser.post("/2fa_check", data={"_auth_code": code_now(secret)})

        claims = await _claims(browser)

    assert finished.status_code == 200, finished.text
    assert claims["amr"] == ["otp", "pop", "user"]
    assert "mfa" not in cast("list[str]", claims["amr"])
