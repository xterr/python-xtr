from __future__ import annotations

import pytest

from xtr_asset import CachePolicy


@pytest.mark.parametrize(
    ("policy", "cache_control"),
    [
        (CachePolicy.IMMUTABLE, "public, max-age=31536000, immutable"),
        (CachePolicy.VALIDATORS, "no-cache"),
        (CachePolicy.NO_CACHE, "no-cache"),
        (CachePolicy.NO_STORE, "no-store"),
    ],
)
def test_each_policy_tells_browsers_how_long_to_keep_a_file(
    policy: CachePolicy, cache_control: str
) -> None:
    assert policy.cache_control == cache_control


@pytest.mark.parametrize(
    ("policy", "validated"),
    [
        (CachePolicy.IMMUTABLE, True),
        (CachePolicy.VALIDATORS, True),
        (CachePolicy.NO_CACHE, False),
        (CachePolicy.NO_STORE, False),
    ],
)
def test_only_a_file_kept_until_it_changes_carries_what_says_whether_it_did(
    policy: CachePolicy, validated: bool
) -> None:
    assert policy.validated is validated


@pytest.mark.parametrize("setting", ["immutable", "validators", "no_cache", "no_store"])
def test_a_policy_is_named_as_a_package_configures_it(setting: str) -> None:
    assert CachePolicy(setting).value == setting
