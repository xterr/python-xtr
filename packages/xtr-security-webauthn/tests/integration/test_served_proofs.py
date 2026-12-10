"""What a passkey sign-in proves, served: the methods its token records, and what they grant.

A hardware-secured key (``hwk``) is proved only by a device-bound passkey whose
registration's basic attestation chains to a configured root; any other
device-bound one proves possession (``pop``), and a synced one a software key
(``swk``). An attestation authority's or an anonymising one's — a TPM's, an
Apple device's — is never trusted, so its records here are stored as such a
registration stores them. The user verified (``mfa``) is what the voter grants.
"""

from __future__ import annotations

from typing import Literal

import pytest

from tests.fixtures.passkey_app.anchors import AUTHORITY
from tests.fixtures.passkey_app.config import TRUSTED_ENV
from tests.support.served_passkeys import Stores, beside, json_of, registered, serving, signed_in
from tests.support.virtual_authenticator import Flags, VirtualAuthenticator
from xtr_security_webauthn.attestation_type import AttestationType

pytestmark = pytest.mark.anyio

_SYNCED = Flags(backup_eligible=True, backup_state=True)


@pytest.mark.parametrize(
    ("env", "attestation", "flags", "proofs"),
    [
        (TRUSTED_ENV, "basic", Flags(), ["hwk", "mfa", "user"]),
        (TRUSTED_ENV, "basic", _SYNCED, ["mfa", "swk", "user"]),
        ("test", "basic", Flags(), ["mfa", "pop", "user"]),
        (TRUSTED_ENV, "self", Flags(), ["mfa", "pop", "user"]),
        (TRUSTED_ENV, "none", Flags(), ["mfa", "pop", "user"]),
    ],
)
async def test_a_hardware_key_is_proved_only_under_a_trusted_basic_attestation(
    env: str, attestation: Literal["none", "self", "basic"], flags: Flags, proofs: list[str]
) -> None:
    stores = Stores(VirtualAuthenticator(certificate_authority=AUTHORITY))
    async with serving(stores, env=env) as client, beside(client) as later:
        _ = await signed_in(client, stores, await stores.holding())
        answer, made = await registered(client, stores, attestation=attestation, flags=flags)

        _ = await signed_in(later, stores, made, flags=flags)
        me = json_of(await later.get("/me"))

    assert answer.status_code == 201, answer.text
    assert me["proofs"] == proofs


@pytest.mark.parametrize(
    ("attestation_type", "flags", "proofs"),
    [
        (AttestationType.ATTESTATION_CA, Flags(), ["mfa", "pop", "user"]),
        (AttestationType.ANONYMIZATION_CA, Flags(), ["mfa", "pop", "user"]),
        (AttestationType.ANONYMIZATION_CA, _SYNCED, ["mfa", "swk", "user"]),
    ],
)
async def test_an_authority_s_attestation_never_proves_a_hardware_key(
    attestation_type: AttestationType, flags: Flags, proofs: list[str]
) -> None:
    stores = Stores()
    async with serving(stores, env=TRUSTED_ENV) as client:
        credential = await stores.holding(attestation_type=attestation_type, flags=flags)

        _ = await signed_in(client, stores, credential, flags=flags)
        me = json_of(await client.get("/me"))

    assert me["proofs"] == proofs


@pytest.mark.parametrize(("flags", "status"), [(Flags(), 200), (Flags(user_verified=False), 403)])
async def test_only_a_sign_in_that_verified_its_user_is_granted_a_verified_user(
    flags: Flags, status: int
) -> None:
    stores = Stores()
    async with serving(stores) as client:
        _ = await signed_in(client, stores, await stores.holding(), flags=flags)

        answer = await client.get("/verified")

    assert answer.status_code == status
