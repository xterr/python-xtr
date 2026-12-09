"""The bundle: the peers it brings, the factory it opens, and what its hooks register."""

from __future__ import annotations

from importlib.metadata import entry_points
from typing import Final

import pytest
from xtr_dependency_injection import Kernel
from xtr_dependency_injection.testing import assert_zero_config
from xtr_security.bundle import SecurityConfig
from xtr_security_http.authentication.factor_change_guard_interface import (
    FactorChangeGuardInterface,
)
from xtr_security_http.authentication.recency_factor_change_guard import (
    RecencyFactorChangeGuard,
)

from xtr_security_webauthn._webauthn_firewall import WebauthnFirewall
from xtr_security_webauthn.bundle import WebauthnBundle
from xtr_security_webauthn.enrollment import PasskeyInventory
from xtr_security_webauthn.fake_credential.fake_credential_generator_interface import (
    FakeCredentialGeneratorInterface,
)
from xtr_security_webauthn.options_storage.options_storage_interface import (
    OptionsStorageInterface,
)
from xtr_security_webauthn.options_storage.session_options_storage import SessionOptionsStorage

pytestmark = pytest.mark.anyio

_FIXTURE: Final = "tests.fixtures.passkey_app"


def _kernel() -> Kernel:
    return Kernel(_FIXTURE, env="test", debug=True, bundles={WebauthnBundle: {"all": True}})


async def test_the_bundle_builds_and_boots_with_no_configuration() -> None:
    await assert_zero_config(WebauthnBundle)


async def test_listing_the_bundle_alone_brings_its_peers_along() -> None:
    kernel = Kernel(
        WebauthnBundle.__module__,
        env="test",
        bundles={WebauthnBundle: {"all": True}},
        resources=(),
    )

    async with await kernel.boot() as booted:
        active = set(booted.kernel.bundles)

    assert {"security", "clock", "event_dispatcher", "http_kernel", "lock", "cache"} <= active


def test_the_advertised_bundle_is_the_real_one() -> None:
    (advertised,) = entry_points(group="xtr_dependency_injection.bundles", name="webauthn")

    assert advertised.load() is WebauthnBundle


async def test_the_bundle_opens_the_firewall_key_webauthn() -> None:
    async with await _kernel().boot() as booted:
        security = await booted.container.get(SecurityConfig)

    assert [factory.key for factory in security.authenticator_factories].count("webauthn") == 1


async def test_with_no_guard_registered_a_change_is_weighed_by_recency() -> None:
    async with await _kernel().boot() as booted:
        guard = await booted.container.get(FactorChangeGuardInterface)

    assert isinstance(guard, RecencyFactorChangeGuard)


async def test_the_firewall_and_the_services_behind_its_routes_are_registered() -> None:
    async with await _kernel().boot() as booted:
        firewall = await booted.container.get(WebauthnFirewall, qualifier="main")
        storage = await booted.container.get(OptionsStorageInterface)
        decoys = await booted.container.get(FakeCredentialGeneratorInterface)
        inventory = await booted.container.get(PasskeyInventory)

    assert firewall == WebauthnFirewall("main", "default", "default", "default", "main")
    assert isinstance(storage, SessionOptionsStorage)
    assert decoys.generate("nobody")
    assert isinstance(inventory, PasskeyInventory)
