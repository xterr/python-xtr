"""The options refusals a misconfigured secret raises at the first request.

A username-first sign-in needs a usable decoy secret, and the options count needs a
secret of its own; each is checked where it is first used, never generated.
"""

from __future__ import annotations

import pytest

from tests.fixtures.refused_passkeys.config import (
    DECOY_SECRET_VARIABLE,
    ENV_SECRETS_ENV,
    THROTTLING_SECRET_VARIABLE,
)
from tests.support.served_passkeys import OPTIONS, Stores, serving
from xtr_security_webauthn.fake_credential.fake_credential_generator_interface import (
    FakeCredentialGeneratorInterface,
)
from xtr_security_webauthn.fake_credential.simple_fake_credential_generator import (
    SimpleFakeCredentialGenerator,
)

pytestmark = pytest.mark.anyio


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
