"""The ceremonies, their options, and what they need of the relying party, read when first built."""

from __future__ import annotations

import pytest
from xtr_dependency_injection import Kernel
from xtr_dependency_injection.exception.service_resolution_error import ServiceResolutionError

from xtr_security_webauthn.bundle import WebauthnBundle
from xtr_security_webauthn.bundle._ceremony_wiring import required_rp_id
from xtr_security_webauthn.exception import InvalidConfigurationError
from xtr_security_webauthn.options.public_key_credential_request_options_factory import (
    PublicKeyCredentialRequestOptionsFactory,
)
from xtr_security_webauthn.repository.credential_record_repository_interface import (
    CredentialRecordRepositoryInterface,
)

pytestmark = pytest.mark.anyio


def _bare() -> Kernel:
    return Kernel(
        WebauthnBundle.__module__,
        env="test",
        bundles={WebauthnBundle: {"all": True}},
        resources=(),
    )


def test_a_relying_party_id_is_taken_as_written() -> None:
    assert required_rp_id("example.com") == "example.com"


def test_no_relying_party_id_is_refused_naming_the_setting() -> None:
    with pytest.raises(InvalidConfigurationError, match="rp_id"):
        _ = required_rp_id("")


async def test_a_ceremony_needing_the_relying_party_names_it_when_first_built() -> None:
    async with await _bare().boot() as booted:
        with pytest.raises(ServiceResolutionError, match='"rp_id" is empty'):
            _ = await booted.container.get(PublicKeyCredentialRequestOptionsFactory)


async def test_a_store_never_configured_names_the_persistence_when_first_asked_for() -> None:
    async with await _bare().boot() as booted:
        with pytest.raises(ServiceResolutionError, match='"persistence" is not configured'):
            _ = await booted.container.get(CredentialRecordRepositoryInterface)
