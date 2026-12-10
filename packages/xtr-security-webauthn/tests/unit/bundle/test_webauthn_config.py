"""What the passkey bundle is configured with."""

from __future__ import annotations

import pytest
from xtr_dependency_injection import env

from tests.fixtures.attestation_anchors import YUBICO_U2F_ROOT
from xtr_security_webauthn.bundle import (
    CacheOptionsStorageConfig,
    SessionOptionsStorageConfig,
    WebauthnConfig,
)
from xtr_security_webauthn.exception import InvalidConfigurationError


def test_it_builds_with_no_argument() -> None:
    config = WebauthnConfig()

    assert (config.rp_id, config.allowed_origins, config.persistence) == ("", (), None)
    assert set(config.creation_profiles) == set(config.request_profiles) == {"default"}
    assert isinstance(config.options_storage, SessionOptionsStorageConfig)
    assert config.signal_unknown_credentials is True
    assert config.fake_credentials_secret is None


def test_the_decoys_secret_never_shows() -> None:
    config = WebauthnConfig(fake_credentials_secret="a-very-secret-value-for-the-decoys-012")

    assert "a-very-secret" not in repr(config)


@pytest.mark.parametrize(
    ("origins", "subdomains"),
    [
        (("https://example.com",), False),
        (("https://example.com:8443", "https://login.example.com"), True),
    ],
)
def test_origins_under_the_relying_party_are_taken(
    origins: tuple[str, ...], subdomains: bool
) -> None:
    config = WebauthnConfig(
        rp_id="example.com", allowed_origins=origins, allow_subdomains=subdomains
    )

    assert config.allowed_origins == origins


@pytest.mark.parametrize(
    ("origins", "subdomains"),
    [
        (("https://login.example.com",), False),
        (("https://example.org",), True),
        (("https://evilexample.com",), True),
        (("not an origin",), False),
    ],
)
def test_an_origin_outside_the_relying_party_is_refused_naming_both_settings(
    origins: tuple[str, ...], subdomains: bool
) -> None:
    with pytest.raises(InvalidConfigurationError, match=r"allowed_origins.*rp_id"):
        _ = WebauthnConfig(
            rp_id="example.com", allowed_origins=origins, allow_subdomains=subdomains
        )


def test_an_origin_beside_a_relying_party_read_from_the_environment_waits_for_its_use() -> None:
    config = WebauthnConfig(rp_id=env("WEBAUTHN_RP_ID"), allowed_origins=("https://example.org",))

    assert config.allowed_origins == ("https://example.org",)


def test_a_trust_anchor_that_reads_is_kept() -> None:
    assert WebauthnConfig(trust_anchors=(YUBICO_U2F_ROOT,)).trust_anchors == (YUBICO_U2F_ROOT,)


def test_a_trust_anchor_that_does_not_read_is_refused_naming_it() -> None:
    with pytest.raises(InvalidConfigurationError, match=r"trust_anchors"):
        _ = WebauthnConfig(trust_anchors=(b"not a certificate",))


def test_a_cache_storage_holds_its_claims_a_while() -> None:
    assert CacheOptionsStorageConfig().lock_ttl == 30.0
    with pytest.raises(InvalidConfigurationError, match=r"options_storage\.lock_ttl"):
        _ = CacheOptionsStorageConfig(lock_ttl=0)
