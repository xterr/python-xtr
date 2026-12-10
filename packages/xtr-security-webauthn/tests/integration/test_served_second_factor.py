"""Changing passkeys beside a second factor, served: a sign-in must have proved one.

A user holding an authenticator app in the realm changes no passkey after a
sign-in that proved no second factor — even on a firewall running no second
step; a passkey that verified its user proved one.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Final

import pytest
from xtr_security_two_factor import TotpCredentialRepositoryInterface
from xtr_security_two_factor.bundle import TwoFactorBundle
from xtr_security_two_factor.model import TotpCredential
from xtr_security_two_factor.repository import in_memory as second_factors

from tests.support.records import EARLIER
from tests.support.served_passkeys import Stores, json_of, serving, signed_in
from tests.support.virtual_authenticator import Flags
from xtr_security_webauthn._endpoint_paths import REGISTRATION_OPTIONS_PATH

if TYPE_CHECKING:
    from collections.abc import Hashable

pytestmark = pytest.mark.anyio

_FIXTURE: Final = "tests.fixtures.second_factor_passkeys"


async def _holding_an_app() -> second_factors.TotpCredentialRepository:
    """Return the apps' store, holding ada's confirmed app in the passkeys' realm."""
    apps = second_factors.TotpCredentialRepository()
    enrolled = TotpCredential("app", "default", "ada", secret="sealed", created_at=EARLIER)
    await apps.save(enrolled.confirm(EARLIER))
    return apps


@pytest.mark.parametrize(
    ("flags", "status", "error"),
    [
        (Flags(user_verified=False), 403, "second_factor_required"),
        (Flags(), 200, None),
    ],
)
async def test_a_user_holding_an_app_changes_passkeys_only_after_a_second_factor(
    flags: Flags, status: int, error: str | None
) -> None:
    stores = Stores()
    apps = await _holding_an_app()
    overrides: dict[type | tuple[type, Hashable], object] = {
        TotpCredentialRepositoryInterface: apps,
        second_factors.TotpCredentialRepository: apps,
    }
    async with serving(
        stores, fixture=_FIXTURE, bundles=(TwoFactorBundle,), overrides=overrides
    ) as client:
        _ = await signed_in(client, stores, await stores.holding(), flags=flags)

        answer = await client.post(REGISTRATION_OPTIONS_PATH, json={})

    assert answer.status_code == status, answer.text
    assert json_of(answer).get("error") == error
