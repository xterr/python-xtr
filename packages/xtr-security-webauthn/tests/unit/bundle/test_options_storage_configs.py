"""Where a ceremony's pending options wait: the session, or a cache pool."""

from __future__ import annotations

import pytest

from xtr_security_webauthn.bundle import CacheOptionsStorageConfig, SessionOptionsStorageConfig
from xtr_security_webauthn.exception import InvalidConfigurationError


def test_each_names_its_kind() -> None:
    assert (SessionOptionsStorageConfig().type, CacheOptionsStorageConfig().type) == (
        "session",
        "cache",
    )


@pytest.mark.parametrize("lock_ttl", [0, -1.5])
def test_a_claim_that_would_never_hold_is_refused(lock_ttl: float) -> None:
    with pytest.raises(InvalidConfigurationError, match="lock_ttl"):
        _ = CacheOptionsStorageConfig(lock_ttl=lock_ttl)
